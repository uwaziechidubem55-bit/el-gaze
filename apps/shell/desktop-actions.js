// Native-only provider-backed actions used by EL Action Search and App Center.
(function(root){'use strict';
 async function adsb(latitude,longitude,radius,consent){
  if(!consent)throw new Error('Consent is required before sending coordinates to ADSB.lol.');
  const params=new URLSearchParams({lat:String(latitude),lon:String(longitude),radius:String(radius)});
  const response=await fetch('/api/research/adsb?'+params.toString(),{headers:{Accept:'application/json','X-EL-Consent':'user-confirmed'}});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Flight-data request failed.');return data;
 }
 async function overpass(term,location,radius,consent){
  if(!consent)throw new Error('Consent is required before sending search terms to OpenStreetMap.');
  const params=new URLSearchParams({term,location,radius:String(radius)});
  const response=await fetch('/api/research/overpass?'+params.toString(),{headers:{Accept:'application/json','X-EL-Consent':'user-confirmed'}});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Overpass query failed.');return data;
 }
 async function grayhat(bucket,keywords,apiKey,authorized,consent){
  if(!consent||!authorized)throw new Error('Consent and an authorized bucket scope are required.');
  const response=await fetch('/api/research/grayhat',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({bucket,keywords,apiKey,authorized})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'GrayHatWarfare search failed.');return data;
 }
 async function tineye(imageUrl,apiKey,consent){ 
  if(!consent)throw new Error('Consent is required before sending the image URL and API key to TinEye.');
  const response=await fetch('/api/research/tineye',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({imageUrl,apiKey})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'TinEye search failed.');return data;
 }
 async function urlscanSubmit(url,apiKey,visibility,consent){ 
  if(!consent)throw new Error('Consent is required before submitting a URL to URLScan.io.');
  const response=await fetch('/api/research/urlscan/submit',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({url,apiKey,visibility})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'URLScan submission failed.');return data;
 }
 async function urlscanResult(uuid,apiKey,consent){
  if(!consent)throw new Error('Consent is required before retrieving URLScan results.');
  const response=await fetch('/api/research/urlscan/result',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({uuid,apiKey})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'URLScan result unavailable.');return data;
 }
 async function wigle(latitude,longitude,radiusKm,username,apiKey,consent){
  if(!consent)throw new Error('Consent is required before sending the area and credentials to WiGLE.');
  const response=await fetch('/api/research/wigle',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({latitude,longitude,radiusKm,username,apiKey})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'WiGLE search failed.');return data;
 }
 async function assetMonitorList(){
  const response=await fetch('/api/monitor/assets',{headers:{Accept:'application/json'}});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Asset list unavailable.');return data;
 }
 async function assetMonitorAdd(target,ports,authorized,consent){
  if(!consent||!authorized)throw new Error('Confirm authorization and local monitoring before adding an asset.');
  const response=await fetch('/api/monitor/assets/add',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({target,ports,authorized})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Could not add this asset.');return data;
 }
 async function assetMonitorCheck(assetId,consent){
  if(!consent)throw new Error('Confirm the check for this saved asset.');
  const response=await fetch('/api/monitor/assets/check',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({assetId})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Asset check failed.');return data;
 }
 async function assetMonitorCheckAll(consent){
  if(!consent)throw new Error('Confirm checks for your saved assets.');
  const response=await fetch('/api/monitor/assets/check-all',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Asset checks failed.');return data;
 }
 async function assetMonitorRemove(assetId,consent){
  if(!consent)throw new Error('Confirm removal of the saved asset.');
  const response=await fetch('/api/monitor/assets/remove',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({assetId})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Could not remove this asset.');return data;
 }
 async function censysLookup(host,personalAccessToken,consent){
  if(!consent)throw new Error('Consent is required before sending the IP and Censys token.');
  const response=await fetch('/api/research/censys',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({host,personalAccessToken})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Censys lookup failed.');return data;
 }
 async function flatpakSearch(query,consent){
  if(!consent)throw new Error('Consent is required before sending the app query to Flathub.');
  const response=await fetch('/api/apps/flatpak/search?query='+encodeURIComponent(query),{headers:{Accept:'application/json','X-EL-Consent':'user-confirmed'}});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'App search failed.');return data;
 }
 async function flatpakInstall(appId,consent){
  if(!consent)throw new Error('Confirm the per-user Flathub install first.');
  const response=await fetch('/api/apps/flatpak/install',{method:'POST',headers:{'Content-Type':'application/json','X-EL-Consent':'user-confirmed'},body:JSON.stringify({appId})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'App install failed.');return data;
 }
 async function openChrome(){
  const response=await fetch('/api/apps/open-chrome',{method:'POST',headers:{'Content-Type':'application/json'}});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Chrome could not be launched.');return data;
 }
 async function openOpenUltron(){
  const response=await fetch('/api/apps/open-openultron',{method:'POST',headers:{'Content-Type':'application/json'}});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'OpenUltron could not be launched.');return data;
 }
 async function openUltronStatus(){const response=await fetch('/api/apps/open-openultron/status',{headers:{Accept:'application/json'}});const data=await response.json();if(!response.ok)throw new Error(data.error||'OpenUltron status unavailable.');return data}
 root.ELGazeDesktopActions={adsb,overpass,wigle,grayhat,tineye,urlscanSubmit,urlscanResult,censysLookup,assetMonitorList,assetMonitorAdd,assetMonitorCheck,assetMonitorCheckAll,assetMonitorRemove,flatpakSearch,flatpakInstall,openChrome,openOpenUltron,openUltronStatus};
 if(typeof module!=='undefined'&&module.exports)module.exports=root.ELGazeDesktopActions;
})(typeof globalThis!=='undefined'?globalThis:this);
