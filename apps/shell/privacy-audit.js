/* Heuristic audit of a user-selected saved HTML file; never fetches or uploads it. */
(function(root){'use strict';
const MAX_BYTES=2*1024*1024;
const TRACKER_HINTS=['google-analytics.com','googletagmanager.com','doubleclick.net','facebook.net','connect.facebook.com','hotjar.com','segment.io','mixpanel.com','clarity.ms','tiktok.com'];
function auditHtml(text,filename='saved-page.html'){
  if(typeof text!=='string')throw new TypeError('Read a local HTML text file first.');
  if(new TextEncoder().encode(text).length>MAX_BYTES)throw new RangeError('HTML file exceeds the 2 MB local audit limit.');
  const external=new Set(),scripts=new Set(),forms=[],trackers=new Set();let inlineHandlers=0;
  const tags=text.match(/<[a-z][^>]*>/gi)||[];
  for(const tag of tags){
    const script=/^<script\b/i.test(tag);
    const attrRe=/\b(src|href|action)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/gi;let m;
    while((m=attrRe.exec(tag))){const attr=m[1].toLowerCase(),value=m[2]??m[3]??m[4]??'';let url;try{url=new URL(value)}catch{continue}if(url.protocol!=='http:'&&url.protocol!=='https:')continue;external.add(url.origin);if(script&&attr==='src')scripts.add(url.href);for(const hint of TRACKER_HINTS)if(url.hostname===hint||url.hostname.endsWith('.'+hint))trackers.add(url.hostname);if(/^<form\b/i.test(tag)&&attr==='action')forms.push({origin:url.origin,method:(tag.match(/\bmethod\s*=\s*["']?([^\s"'>]+)/i)||[])[1]?.toUpperCase()||'GET'});
    }
    if(/\bon[a-z]+\s*=/i.test(tag))inlineHandlers++;
  }
  const findings=[];
  if(external.size)findings.push({level:'review',title:'External origins referenced',count:external.size,details:[...external].sort()});
  if(scripts.size)findings.push({level:'review',title:'Remote scripts referenced',count:scripts.size,details:[...scripts].sort()});
  if(trackers.size)findings.push({level:'privacy',title:'Known analytics/tracking hostnames matched',count:trackers.size,details:[...trackers].sort()});
  if(forms.length)findings.push({level:'review',title:'Forms submit to remote origins',count:forms.length,details:forms});
  if(inlineHandlers)findings.push({level:'review',title:'Inline event-handler attributes',count:inlineHandlers});
  return {filename,bytes:new TextEncoder().encode(text).length,checkedAt:new Date().toISOString(),counts:{externalOrigins:external.size,remoteScripts:scripts.size,knownTrackerHosts:trackers.size,remoteForms:forms.length,inlineHandlers},findings,limitations:'Heuristic inspection of this saved HTML file only. It does not execute the page, inspect network traffic/cookies, detect all trackers, or make legal/security conclusions.'};
}
const api={auditHtml,MAX_BYTES};root.ELGazePrivacyAudit=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
