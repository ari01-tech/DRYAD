const $ = (id) => document.getElementById(id);
let map, markers = [], currentRegion = "Muscat", analysisCache = {};

const regionFallback = [
 ["Muscat",23.588,58.383],["Dhofar",17.019,54.090],["Musandam",26.197,56.246],
 ["Al Buraimi",24.251,55.793],["Al Dakhiliyah",22.933,57.533],["Al Dhahirah",23.226,56.516],
 ["Al Wusta",19,56.3],["North Al Batinah",24.3,56.7],["South Al Batinah",23.45,57],
 ["North Al Sharqiyah",22.6,58.5],["South Al Sharqiyah",22,59.3]
];

function toast(message){const el=$("toast");el.textContent=message;el.classList.add("show");setTimeout(()=>el.classList.remove("show"),2800)}
function fmt(v,d=1){return v===null||v===undefined||!Number.isFinite(Number(v))?"—":Number(v).toFixed(d)}
function riskColor(level){return level==="High"?"#df7d70":level==="Elevated"?"#e4b36a":"#a9d36d"}
function initMap(){
  map=L.map("map",{scrollWheelZoom:false,zoomControl:true}).setView([21.5,57.5],5.4);
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",{
    maxZoom:18,attribution:"Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics"
  }).addTo(map);
  L.tileLayer("https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",{
    maxZoom:18,opacity:.75,attribution:""
  }).addTo(map);
  regionFallback.forEach(([name,lat,lon])=>{
    const marker=L.circleMarker([lat,lon],{radius:5,color:"#0d1718",weight:1.5,fillColor:"#a9d36d",fillOpacity:.95}).addTo(map);
    marker.bindTooltip(name,{direction:"top"});
    marker.on("click",()=>selectRegion(name));
    markers.push({name,marker});
  });
}
function setMarkerRisk(name,level){
  const item=markers.find(x=>x.name===name);
  if(item)item.marker.setStyle({fillColor:riskColor(level),radius:name===currentRegion?8:5});
}
async function loadRegions(){
  try{
    const res=await fetch("/api/regions");if(!res.ok)throw Error();
    const regions=await res.json();
    $("regionSelect").innerHTML=regions.map(r=>`<option value="${r.name}">${r.name}</option>`).join("");
  }catch(e){$("regionSelect").innerHTML=regionFallback.map(r=>`<option>${r[0]}</option>`).join("")}
}
function renderForecast(rows){
  const grid=$("forecastGrid");
  if(!rows||!rows.length){grid.innerHTML='<div class="loading-row">Forecast data is not available.</div>';return}
  grid.innerHTML=rows.map(r=>{
    const date=new Date(r.date+"T12:00:00Z");
    const day=date.toLocaleDateString("en",{weekday:"short",timeZone:"UTC"});
    const rain=Number(r.rain_mm||0);
    const icon=rain>=5?"☂":rain>=1?"☁":"☀";
    return `<div class="forecast-day"><b>${day}</b><div class="weather-icon">${icon}</div><strong>${fmt(r.max_temp_c,0)}°</strong><small>${fmt(r.rain_mm,1)} mm rain</small></div>`;
  }).join("");
}
function render(data){
  const risk=data.risk_level, score=data.risk_score;
  $("riskLevel").textContent=risk;
  $("riskDot").style.background=riskColor(risk);
  $("riskBar").style.width=(score===null?0:score)+"%";
  $("riskBar").style.background=riskColor(risk);
  $("riskNote").textContent=score===null?"Insufficient rainfall baseline for a reliable comparison.":`Screening score ${score}/100 · heuristic, not an official alert`;
  $("rainTotal").textContent=fmt(data.current_rainfall_mm);
  $("rainDelta").textContent=data.rainfall_anomaly_pct===null?"Seasonal comparison unavailable":`${data.rainfall_anomaly_pct>0?"+":""}${fmt(data.rainfall_anomaly_pct)}% vs baseline`;
  $("rainDelta").style.color=data.rainfall_anomaly_pct!==null&&data.rainfall_anomaly_pct<0?"#e4b36a":"#a9d36d";
  $("tempAnomaly").textContent=data.temperature_anomaly_c===null?"—":(data.temperature_anomaly_c>0?"+":"")+fmt(data.temperature_anomaly_c);
  $("tempBaseline").textContent=`Baseline: ${fmt(data.baseline_mean_temp_c)} °C`;
  $("periodDays").textContent=data.period_days;
  $("dataDate").textContent=`Observations through ${data.retrieved_for}`;
  $("updated").textContent=`Data through ${data.retrieved_for}`;
  $("selectedTitle").textContent=data.region;
  $("rainDeviation").textContent=data.rainfall_anomaly_pct===null?"Unavailable":`${data.rainfall_anomaly_pct>0?"+":""}${fmt(data.rainfall_anomaly_pct)}%`;
  $("rainExplanation").textContent=data.rainfall_anomaly_pct===null?"The historical rainfall baseline is too low for a percentage comparison.":data.rainfall_anomaly_pct<0?`The last 90 days received ${fmt(Math.abs(data.rainfall_anomaly_pct))}% less rainfall than the seasonal reference.`:`The last 90 days received ${fmt(data.rainfall_anomaly_pct)}% more rainfall than the seasonal reference.`;
  $("temperatureSignal").textContent=(data.temperature_anomaly_c>0?"+":"")+fmt(data.temperature_anomaly_c)+" °C";
  $("temperatureExplanation").textContent=`90-day mean ${fmt(data.current_mean_temp_c)} °C compared with a historical mean of ${fmt(data.baseline_mean_temp_c)} °C.`;
  $("methodNote").textContent=data.methodology;
  renderForecast(data.forecast_7_days);
  setMarkerRisk(data.region,risk);
}
async function selectRegion(name){
  currentRegion=name;$("regionSelect").value=name;
  $("selectedTitle").textContent=name;$("riskLevel").textContent="Loading…";
  $("forecastGrid").innerHTML='<div class="loading-row">Fetching provider observations and forecast…</div>';
  try{
    const response=await fetch(`/api/analyze?region=${encodeURIComponent(name)}`);
    const payload=await response.json();
    if(!response.ok)throw Error(payload.detail||"Unable to retrieve data");
    analysisCache[name]=payload;render(payload);
    toast(`Analysis updated · ${name}`);
  }catch(err){
    $("riskLevel").textContent="Unavailable";$("riskNote").textContent=err.message;
    $("forecastGrid").innerHTML='<div class="loading-row">The provider could not return forecast data. Check your connection and try again.</div>';
    toast("Could not load climate data");
  }
}
async function refresh(){await selectRegion(currentRegion)}
$("regionSelect").addEventListener("change",e=>selectRegion(e.target.value));
$("refreshBtn").addEventListener("click",refresh);
(async()=>{initMap();await loadRegions();$("regionSelect").value=currentRegion;await selectRegion(currentRegion)})();
