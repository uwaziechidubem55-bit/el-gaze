# Master peon - Penetration & AI Navigator
# Copyright (C) 2026 UWAZIE DANIEL CHIDUBEM 
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from config.database import get_db
from backend import models
from backend.auth import require_admin
from backend.tool_modules.executor import TOOL_COMMANDS, execute

router = APIRouter(prefix="/api/admin", tags=["admin"])

class ApprovalIn(BaseModel):
    authorized: bool = False
    scope: str = Field(default="", max_length=500)

class RunToolIn(ApprovalIn):
    tool: str = Field(min_length=1, max_length=50)
    args: list[str] = Field(default_factory=list, max_length=80)

def validate_authorized_scope(authorized: bool, scope: str, args: list[str]) -> str:
    confirmed_scope = scope.strip()
    if authorized is not True or len(confirmed_scope) < 3:
        raise HTTPException(400, "Confirm authorized scope; include the matching target/path when tool arguments specify one.")
    if args and confirmed_scope.casefold() not in " ".join(args).casefold():
        raise HTTPException(400, "When arguments name a target or file, the confirmed scope must appear in them; review the request and scope again.")
    return confirmed_scope[:500]

@router.post("/run-tool")
async def run_tool(body: RunToolIn, db: Session = Depends(get_db), admin=Depends(require_admin)):
    tool = body.tool.strip().lower()
    if tool not in TOOL_COMMANDS:
        raise HTTPException(400, "Tool is not in the available tool allowlist.")
    if not all(isinstance(arg, str) and len(arg) <= 2000 for arg in body.args) or sum(len(arg) for arg in body.args) > 8000:
        raise HTTPException(400, "Tool arguments must be bounded strings totaling no more than 8000 characters.")
    scope = validate_authorized_scope(body.authorized, body.scope, body.args)
    req = models.ToolRequest(user_id=admin.id, tool=tool, args=json.dumps(body.args), status="RUNNING")
    db.add(req)
    db.flush()
    db.add(models.ToolApprovalAudit(request_id=req.id, admin_user_id=admin.id, authorized_scope=scope))
    db.commit()
    try:
        output = await execute(req.id, tool, body.args)
        req.output = output
        req.status = "DONE"
        db.commit()
        return {"ok": True, "request_id": req.id, "tool": tool, "output": output[-100000:]}
    except Exception as exc:
        req.status = "FAILED"
        req.output = "Tool execution failed; see local service logs."
        db.commit()
        raise HTTPException(500, "Tool execution failed.") from exc

@router.get("/stats")
def stats(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return {"users": db.query(models.User).count(),
            "pending": db.query(models.ToolRequest)
                       .filter(models.ToolRequest.status == "PENDING").count()}

@router.get("/audit")
def approval_audit(db: Session = Depends(get_db), admin=Depends(require_admin)):
    rows = (db.query(models.ToolApprovalAudit, models.ToolRequest)
            .join(models.ToolRequest, models.ToolApprovalAudit.request_id == models.ToolRequest.id)
            .order_by(models.ToolApprovalAudit.created_at.desc()).limit(100).all())
    return [{"request_id": audit.request_id, "tool": request.tool, "args": request.args,
             "authorized_scope": audit.authorized_scope, "admin_user_id": audit.admin_user_id,
             "created_at": str(audit.created_at)} for audit, request in rows]

@router.get("/queue")
def queue(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return [{"id": r.id, "user_id": r.user_id, "tool": r.tool, "args": r.args,
             "status": r.status, "created": str(r.created_at)}
            for r in db.query(models.ToolRequest)
            .filter(models.ToolRequest.status == "PENDING")
            .order_by(models.ToolRequest.id).all()]

@router.post("/approve/{rid}")
async def approve(rid: int, body: ApprovalIn, db: Session = Depends(get_db), admin=Depends(require_admin)):
    req = db.query(models.ToolRequest).get(rid)
    if not req: raise HTTPException(404, "Not found")
    if req.status != "PENDING": raise HTTPException(409, "Request is not pending")
    if req.tool not in TOOL_COMMANDS:
        req.status = "DENIED"
        req.denial_reason = "Tool is not in the approved tool allowlist"
        db.commit()
        raise HTTPException(400, "Tool is not in the approved tool allowlist")
    try:
        args = json.loads(req.args or "[]")
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            raise ValueError("Tool arguments must be a list of strings")
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        req.status = "DENIED"
        req.denial_reason = "Invalid tool arguments"
        db.commit()
        raise HTTPException(400, "Invalid tool arguments") from exc
    scope = validate_authorized_scope(body.authorized, body.scope, args)
    db.add(models.ToolApprovalAudit(request_id=req.id, admin_user_id=admin.id, authorized_scope=scope))
    req.status = "RUNNING"
    db.commit()
    try:
        output = await execute(req.id, req.tool, args)
        req.output = output
        req.status = "DONE"
    except Exception:
        req.status = "FAILED"
        req.output = "Tool execution failed; see server logs."
        db.commit()
        raise HTTPException(500, "Tool execution failed")
    db.commit()
    return {"ok": True, "tool": req.tool, "output_preview": req.output[:500]}

@router.post("/deny/{rid}")
def deny(rid: int, reason: str = "", db: Session = Depends(get_db), admin=Depends(require_admin)):
    req = db.query(models.ToolRequest).get(rid)
    if not req: raise HTTPException(404, "Not found")
    req.status = "DENIED"
    req.denial_reason = reason
    db.commit()
    return {"ok": True}

@router.get("/users")
def users(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return [{"id": u.id, "username": u.username, "email": u.email, "tier": u.tier,
             "expiry": str(u.tier_expiry) if u.tier_expiry else "",
             "suspended": u.suspended}
            for u in db.query(models.User).all()]

@router.post("/users/{uid}/suspend")
def suspend(uid: int, db: Session = Depends(get_db), admin=Depends(require_admin)):
    u = db.query(models.User).get(uid)
    if not u: raise HTTPException(404, "User not found")
    u.suspended = not u.suspended
    db.commit()
    return {"ok": True, "suspended": u.suspended}

@router.get("/policy")
def policy(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return [{"id": r.id, "text": r.text, "active": r.active}
            for r in db.query(models.PolicyRule).all()]

@router.post("/policy/enforce")
def enforce(payload: dict, db: Session = Depends(get_db), admin=Depends(require_admin)):
    for r in db.query(models.PolicyRule).all():
        db.delete(r)
    for text in payload.get("rules", []):
        db.add(models.PolicyRule(text=text))
    db.commit()
    return {"ok": True, "enforced": True}

