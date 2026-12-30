/* Local intent routing for EL. Matches known capabilities only; it never executes network actions itself. */
(function(root){'use strict';
 const ROUTES=[
  {id:'store',kind:'project',appId:'store',patterns:[/\b(app center|install (?:an? )?(?:desktop )?app|find (?:an? )?(?:desktop )?app|install whatsapp|install facebook|install vlc|install gimp|install blender)\b/i]},
  {id:'chrome',kind:'project',appId:'browser',patterns:[/\bgoogle chrome\b/i,/\bchrome browser\b/i,/\bchrome\b/i]},
  {id:'openultron',kind:'project',appId:'openultron',patterns:[/\bopen\s*ultron\b/i,/\bopenultron\b/i,/\bpilot mode\b/i,/\bwake word\b/i,/\bcontrol (my )?(pc|computer|desktop)\b/i]},
  {id:'masterpeon',kind:'project',appId:'masterpeon',patterns:[/\bmaster\s*peon\b/i,/\bpenetration test(ing)?\b/i,/\bnmap\b/i,/\bnikto\b/i,/\bsqlmap\b/i,/\bsecurity (tool|lab|assessment)\b/i]},
  {id:'javis',kind:'project',appId:'javis',patterns:[/\bjavis\b/i,/\bjarvis\s*os\b/i,/\bworkforce dashboard\b/i,/\bsecond brain\b/i]},
  {id:'jarvis',kind:'project',appId:'jarvis',patterns:[/\bjarvis\b/i,/\bvoice assistant\b/i,/\bjarvis assistant\b/i]},
  {id:'hologram',kind:'project',appId:'hologram',patterns:[/\bhologram\b/i,/\bpepper'?s ghost\b/i,/\b4[- ]panel visual\b/i]},
  {id:'censys',kind:'research',moduleId:'censys',patterns:[/\bcensys\b/i,/\bhost lookup\b/i,/\bpublic ip record\b/i]},
  {id:'asset-monitor',kind:'research',moduleId:'asset-monitor',patterns:[/\basset monitor\b/i,/\bmonitor my (?:assets|devices)\b/i,/\bcheck my (?:assets|devices)\b/i]},
  {id:'adsb',kind:'research',moduleId:'flight',patterns:[/\badsb(?:\.lol)?\b/i,/\baircraft\b/i,/\bflight tracking\b/i,/\bplanes? near\b/i]},
  {id:'broadcastify',kind:'research',moduleId:'radio',patterns:[/\bbroadcastify\b/i,/\bpublic radio feed\b/i,/\bpolice scanner feed\b/i]},
  {id:'wigle',kind:'research',moduleId:'signal',patterns:[/\bwigle(?:\.net)?\b/i,/\bwi[- ]?fi (map|mapping|geodata)\b/i,/\bwireless signal map\b/i]},
  {id:'overpass',kind:'research',moduleId:'mapquery',patterns:[/\boverpass(?: turbo)?\b/i,/\bopenstreetmap\b/i,/\bmap data search\b/i]},
  {id:'tineye',kind:'research',moduleId:'imagematch',patterns:[/\btineye(?:\.com)?\b/i,/\breverse image search\b/i,/\bfind (the )?(original|copies of) this image\b/i]},
  {id:'jimpl',kind:'research',moduleId:'metadata',patterns:[/\bjimpl(?:\.com)?\b/i,/\bimage metadata\b/i,/\bremove (photo|image) metadata\b/i,/\bexif\b/i]},
  {id:'forensically',kind:'research',moduleId:'forensics',patterns:[/\bforensically\b/i,/\bimage forensics\b/i,/\bcheck (this )?image for manipulation\b/i]},
  {id:'wayback',kind:'research',moduleId:'archive',patterns:[/\bwayback(?: machine)?\b/i,/\barchived (page|website|url)\b/i,/\bold version of (this )?(page|site)\b/i]},
  {id:'urlscan',kind:'research',moduleId:'webinspect',patterns:[/\burlscan(?:\.io)?\b/i,/\bscan (this )?(url|website|webpage)\b/i,/\bwebsite scan\b/i]},
  {id:'blacklight',kind:'research',moduleId:'webinspect',patterns:[/\bblacklight\b/i,/\btracker audit\b/i,/\btracking on (this )?website\b/i]},
  {id:'canarytokens',kind:'research',moduleId:'canary',patterns:[/\bcanarytokens?\b/i,/\bcanary token\b/i,/\bcreate (a )?honeytoken\b/i]},
  {id:'grayhat',kind:'research',moduleId:'cloudcheck',patterns:[/\bgray\s*hat\s*warfare\b/i,/\bgrayhatwarfare\b/i,/\bcloud bucket search\b/i,/\bsearch (my )?(s3|cloud) bucket\b/i]}
 ];
 function resolve(text){const q=String(text||'').trim();if(!q)return null;for(const route of ROUTES){if(route.patterns.some(pattern=>pattern.test(q)))return {...route,matchedText:q}}return null}
 function suggestInputs(id,text){const q=String(text||'');const url=q.match(/https?:\/\/[^\s<>"']+/i)?.[0]?.replace(/[),.;]+$/,'')||'';const pair=q.match(/(-?\d{1,3}(?:\.\d+)?)\s*[,/]\s*(-?\d{1,3}(?:\.\d+)?)/);const out={};if(id==='store'){const app=q.match(/\b(whatsapp|facebook|vlc|gimp|inkscape|blender|obs studio|spotify)\b/i);if(app)out.appQuery=app[1]}if(['adsb','wigle'].includes(id)&&pair){out.latitude=pair[1];out.longitude=pair[2]}if(['tineye','urlscan','wayback'].includes(id)&&url)out.url=url;if(id==='overpass'){if(/\[out\s*:\s*json\s*\]/i.test(q))out.overpassQL=q.trim().slice(0,5000);else{const match=q.match(/(?:find|search|show|locate)\s+(?:me\s+)?(.+?)\s+(?:in|near|around)\s+([^,;]+(?:,[^,;]+)?)/i);if(match){out.term=match[1].trim();out.location=match[2].trim()}}}if(id==='censys'){const match=q.match(/\b(?:\d{1,3}\.){3}\d{1,3}\b/);if(match)out.host=match[0]}if(id==='grayhat'){const match=q.match(/(?:bucket|scope)\s+([A-Za-z0-9._/-]{3,220})(?:\s+(?:for|with|search)\s+(.+))?/i);if(match){out.bucket=match[1];if(match[2])out.keywords=match[2].trim().replace(/[.!?]+$/,'')}}if(id==='canarytokens'){if(/\b(aws|cloud credential|access key)\b/i.test(q))out.purpose='AWS credential decoy';else if(/\b(dns|hostname|domain)\b/i.test(q))out.purpose='DNS hostname';else if(/\b(document|file|download)\b/i.test(q))out.purpose='Document / file token';else if(/\b(web bug|http|url)\b/i.test(q))out.purpose='Web bug / HTTP URL';const memo=q.match(/(?:for|to monitor|placed? at)\s+(.{3,100})$/i);if(memo)out.memo=memo[1].trim().replace(/[.!?]+$/,'')}return out}
 function matchInstalledAppRequest(text,apps){const requested=String(text||'').toLocaleLowerCase().trim().replace(/^(please\s+)?(open|launch|start|run)\s+(the\s+)?(app|game|program)\s+(called\s+|named\s+)?/,'').replace(/^(please\s+)?(open|launch|start|run)\s+/,'').trim();if(!requested||!Array.isArray(apps))return null;const matches=apps.filter(app=>String(app.name||'').toLocaleLowerCase()===requested);return matches.length===1?matches[0]:null}
 function all(){return ROUTES.map(({id,kind,appId,moduleId})=>({id,kind,appId,moduleId}))}
 const api={resolve,all,suggestInputs,matchInstalledAppRequest};root.ELGazeCapabilityRouter=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
