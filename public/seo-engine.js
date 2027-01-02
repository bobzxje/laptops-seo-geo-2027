'use strict';
/* ============================================================================
   LAPTOPS.VN 2027 — Unified SEO & GEO Intelligence Engine (Single Source of Truth)
   Pure calculation & audit module shared across Overview, Tracking, Share, GEO,
   Action Plan, Monthly Plan, Alerts, and Footer. Zero DOM side effects.
   ============================================================================ */
(function(root){
 const num=x=>x==null||x===''?NaN:Number(String(x).replace(/[,%]/g,''));
 const sum=a=>a.reduce((s,v)=>s+v,0);
 const keyOf=s=>String(s||'').toLowerCase().normalize('NFC').trim();
 const measured=v=>num(v)>0||String(v||'').toLowerCase()==='n/a';
 const goal=(n,v)=>{const x=num(v);return Number.isInteger(x)&&x>=1&&x<=n;};
 const round1=v=>Number.isFinite(v)?Math.round(v*10)/10:NaN;

 // Strict URL validator (rejects blank, "n/a", spaces/notes like "(chưa có trang)")
 function isValidTargetUrl(u){
  const s=String(u||'').trim();
  if(!s||keyOf(s)==='n/a'||/\s|\(chưa có trang\)/i.test(s))return false;
  return /^https:\/\/(?:www\.)?laptops\.vn(?:\/[^\s]*)?$/i.test(s);
 }
 function isValidLiveUrl(u){
  const s=String(u||'').trim();
  if(!s||keyOf(s)==='n/a'||/\s/.test(s))return false;
  return /^https?:\/\/[^\s]+$/i.test(s);
 }
 function normPath(u){
  if(!isValidLiveUrl(u))return '';
  try{
   const p=new URL(u).pathname.replace(/\/+$/,'').toLowerCase();
   return p||'/';
  }catch{
   return String(u||'').trim().toLowerCase().replace(/^https?:\/\/(?:www\.)?laptops\.vn/i,'').replace(/\/+$/,'')||'/';
  }
 }
 function pageTypeOf(r){
  const u=String(r[9]||'').toLowerCase(),k=String(r[3]||'');
  if(u.includes('/san-pham/')||/^Product/i.test(k))return 'Products';
  if(/\/(review|tu-van|tin-tuc)\//.test(u))return 'Blog';
  return 'Cate';
 }
 function liveUrlType(path){
  if(!path)return 'none';
  if(path==='/')return 'Home';
  if(path.startsWith('/san-pham/'))return 'Products';
  if(/^\/(review|tu-van|tin-tuc)\//.test(path))return 'Blog';
  return 'Cate';
 }
 function parseVnDate(d){
  if(!d)return null;
  const s=String(d).trim();
  let m=/^(\d{2})\/(\d{2})\/(\d{2,4})$/.exec(s);
  if(!m)return null;
  let yy=+m[3];if(yy<100)yy+=2000;
  const dt=new Date(yy,+m[2]-1,+m[1]);
  return Number.isNaN(dt.getTime())?null:dt;
 }
 function dateKey(s){
  const dt=parseVnDate(s);
  if(!dt)return '';
  const mm=String(dt.getMonth()+1).padStart(2,'0'),dd=String(dt.getDate()).padStart(2,'0');
  return dt.getFullYear()+mm+dd;
 }
 function vol(rows){return sum(rows.map(r=>{const v=num(r[4]);return Number.isFinite(v)&&v>0?v:0;}));}
 function hit(rows,n,col=5){return rows.filter(r=>goal(n,r[col]));}
 function doneCount(rows,col=5){return rows.filter(r=>measured(r[col])).length;}

 // Map D.rank cluster names (20 sub-clusters) -> 13 Content/Topic Cluster IDs
 const SUB_TO_CC_ID={
  'ThinkPad tổng':'thinkpad','ThinkPad X1, X':'thinkpad','ThinkPad T, E':'thinkpad','ThinkPad P':'thinkpad','ThinkPad X9':'thinkpad',
  'Dell XPS':'dell-xps',
  'Dell Latitude':'dell-latitude',
  'Dell Precision':'dell-precision',
  'Dell Pro + Dell 2026':'dell-pro-2026','Dell Pro Max':'dell-pro-2026',
  'Dell: key chung':'dell-general','Dell Alienware':'dell-general',
  'HP EliteBook':'hp','HP OmniBook, HP AI':'hp',
  'Laptop cũ':'laptop-cu',
  'Văn phòng, doanh nhân':'van-phong-sv','Sinh viên':'van-phong-sv',
  'Workstation, đồ hoạ':'workstation',
  'Gaming':'gaming-other','Legion, IdeaPad, LOQ, ASUS':'gaming-other'
 };
 const CC_FALLBACK_META=[
  {id:'thinkpad',name:'ThinkPad (X1, T, E, P)',short:'ThinkPad',group:'ThinkPad'},
  {id:'dell-xps',name:'Dell XPS',short:'Dell XPS',group:'Dell'},
  {id:'dell-latitude',name:'Dell Latitude',short:'Latitude',group:'Dell'},
  {id:'dell-precision',name:'Dell Precision',short:'Precision',group:'Dell'},
  {id:'dell-pro-2026',name:'Dell Pro / Pro Max 2026',short:'Dell Pro 2026',group:'Dell'},
  {id:'dell-general',name:'Dell Chung & Alienware',short:'Dell Chung',group:'Dell'},
  {id:'hp',name:'HP (EliteBook, OmniBook)',short:'HP',group:'HP'},
  {id:'laptop-cu',name:'Laptop cũ',short:'Laptop cũ',group:'Nhu cầu'},
  {id:'van-phong-sv',name:'Văn phòng & Sinh viên',short:'VP & SV',group:'Nhu cầu'},
  {id:'workstation',name:'Workstation & Đồ hoạ',short:'Workstation',group:'Nhu cầu'},
  {id:'gaming-other',name:'Gaming & Chính hãng mới',short:'Gaming/Khác',group:'Mở rộng'},
  {id:'chinh-hang',name:'Nhận diện Chính hãng',short:'Chính hãng',group:'Thương hiệu'}
 ];

 // ==========================================================================
 // 1. PERIOD-OVER-PERIOD MOVEMENT ENGINE (Section 8)
 // ==========================================================================
 function computePeriodMovements(D,P){
  const total=D.rank.length;
  // Find compatible periods with >=80% measured coverage on the exact 250-key cohort
  const fullPeriods=D.days.map((day,di)=>{
   const meas=D.matrix.filter(r=>measured(r[di])).length;
   const t3=D.matrix.filter(r=>goal(3,r[di])).length;
   const t5=D.matrix.filter(r=>goal(5,r[di])).length;
   const t10=D.matrix.filter(r=>goal(10,r[di])).length;
   const vAll=vol(D.rank);
   const v3=sum(D.rank.map((r,idx)=>goal(3,D.matrix[idx][di])?(num(r[4])||0):0));
   const v10=sum(D.rank.map((r,idx)=>goal(10,D.matrix[idx][di])?(num(r[4])||0):0));
   return {
    day,di,dk:dateKey(day),dt:parseVnDate(day),measured:meas,
    compatible:meas>=Math.ceil(total*0.8),
    top3:t3,top5:t5,top10:t10,
    sov3:vAll?round1(100*v3/vAll):NaN,
    sov10:vAll?round1(100*v10/vAll):NaN
   };
  }).filter(p=>p.compatible).sort((a,b)=>b.dk.localeCompare(a.dk));

  // Deduplicate by date string
  const uniquePeriods=[];
  const seenDk=new Set();
  for(const p of fullPeriods){if(!seenDk.has(p.dk)){seenDk.add(p.dk);uniquePeriods.push(p);}}

  const latest=uniquePeriods[0]||null;
  const baseline=uniquePeriods[uniquePeriods.length-1]||null;
  const prev=uniquePeriods.length>=2?uniquePeriods[1]:null;
  const hasComparison=!!(latest&&prev);

  // AIO monthly periods with >=80% measured coverage
  const aioPeriods=[];
  for(let m=0;m<12;m++){
   const vals=(D.aioByKey||[]).map(r=>r[m]).filter(Boolean);
   if(vals.length>=Math.ceil(total*0.8)){
    const hasAio=vals.filter(v=>v!=='Không AIO').length;
    const vis=vals.filter(v=>['Cả hai','Trích','Nhắc'].includes(v)).length;
    aioPeriods.push({month:m+1,measured:vals.length,hasAio,vis,visRate:hasAio?round1(100*vis/hasAio):NaN});
   }
  }
  const hasAioComparison=aioPeriods.length>=2;
  const aioDelta=hasAioComparison?round1(aioPeriods[aioPeriods.length-1].visRate-aioPeriods[aioPeriods.length-2].visRate):null;

  // Cohort stability: identify 45 new 2027 keywords vs 205 legacy cohort
  const new2027Count=D.rank.filter(r=>r[3]==='Mới 2027').length;
  const legacy205Count=total-new2027Count;

  if(!hasComparison){
   return {
    hasComparison:false,
    hasAioComparison,
    periods:uniquePeriods,
    aioPeriods,
    latest,
    baseline,
    prev:null,
    statusLabel:latest?'Kỳ nền (Baseline '+latest.day+') — Chưa có kỳ đo đối chiếu tương thích':'Chưa có kỳ đo đủ mẫu',
    cohort:{total,legacy205Count,new2027Count,comparableIntersection:latest?latest.measured:0,cohortChangedCount:0},
    upCount:null,downCount:null,unchangedCount:null,
    newTop3:null,droppedTop3:null,newTop10:null,lostRanking:null,
    top3Delta:null,top5Delta:null,top10Delta:null,
    sov3Delta:null,sov10Delta:null,aioDelta,
    clusterDeltas:[],
    topMoversUp:[],topMoversDown:[],droppedTop3List:[],newTop3List:[]
   };
  }

  // Strictly compare ONLY the intersection of keywords measured in BOTH latest and prev
  let upCount=0,downCount=0,unchangedCount=0,newTop3=0,droppedTop3=0,newTop10=0,lostRanking=0,comparableIntersection=0,cohortChangedCount=0;
  const topMoversUp=[],topMoversDown=[],droppedTop3List=[],newTop3List=[];
  const clusterMap=new Map();

  D.rank.forEach((r,idx)=>{
   const curV=D.matrix[idx][latest.di],oldV=D.matrix[idx][prev.di];
   const mCur=measured(curV),mOld=measured(oldV);
   if(!mCur||!mOld){cohortChangedCount++;return;}
   comparableIntersection++;
   const cN=num(curV),oN=num(oldV);
   const cIn=Number.isFinite(cN)&&cN>=1,oIn=Number.isFinite(oN)&&oN>=1;
   const c3=goal(3,curV),o3=goal(3,oldV),c10=goal(10,curV),o10=goal(10,oldV);
   if(c3&&!o3){newTop3++;newTop3List.push({idx,kw:r[0],oldV,curV,sv:num(r[4])||0});}
   if(!c3&&o3){droppedTop3++;droppedTop3List.push({idx,kw:r[0],oldV,curV,sv:num(r[4])||0,isFocus:r[11]==='Top 3'});}
   if(c10&&!o10)newTop10++;
   if(!cIn&&oIn)lostRanking++;
   let diff=0;
   if(cIn&&oIn){
    diff=oN-cN;
    if(diff>0){upCount++;topMoversUp.push({idx,kw:r[0],oldV,curV,diff,sv:num(r[4])||0});}
    else if(diff<0){downCount++;topMoversDown.push({idx,kw:r[0],oldV,curV,diff,sv:num(r[4])||0,isFocus:r[11]==='Top 3'});}
    else unchangedCount++;
   }else if(cIn&&!oIn){upCount++;topMoversUp.push({idx,kw:r[0],oldV:'Out',curV,diff:30-cN,sv:num(r[4])||0});}
   else if(!cIn&&oIn){downCount++;topMoversDown.push({idx,kw:r[0],oldV,curV:'Out',diff:oN-35,sv:num(r[4])||0,isFocus:r[11]==='Top 3'});}
   else unchangedCount++;

   const cid=SUB_TO_CC_ID[r[1]]||'other';
   if(!clusterMap.has(cid))clusterMap.set(cid,{id:cid,c3:0,o3:0,cSv3:0,oSv3:0,totSv:0});
   const cm=clusterMap.get(cid),sv=num(r[4])||0;
   cm.totSv+=sv;if(c3){cm.c3++;cm.cSv3+=sv;}if(o3){cm.o3++;cm.oSv3+=sv;}
  });

  topMoversUp.sort((a,b)=>b.diff-a.diff||b.sv-a.sv);
  topMoversDown.sort((a,b)=>a.diff-b.diff||b.sv-a.sv);
  const clusterDeltas=[...clusterMap.values()].map(c=>({
   id:c.id,top3Delta:c.c3-c.o3,
   sov3Delta:c.totSv?round1(100*(c.cSv3-c.oSv3)/c.totSv):null
  }));

  return {
   hasComparison:true,hasAioComparison,periods:uniquePeriods,aioPeriods,latest,baseline,prev,
   statusLabel:'So sánh '+latest.day+' vs '+prev.day+' ('+comparableIntersection+' key cùng mẫu)',
   cohort:{total,legacy205Count,new2027Count,comparableIntersection,cohortChangedCount},
   upCount,downCount,unchangedCount,newTop3,droppedTop3,newTop10,lostRanking,
   top3Delta:latest.top3-prev.top3,top5Delta:latest.top5-prev.top5,top10Delta:latest.top10-prev.top10,
   sov3Delta:round1(latest.sov3-prev.sov3),sov10Delta:round1(latest.sov10-prev.sov10),aioDelta,
   clusterDeltas,topMoversUp:topMoversUp.slice(0,10),topMoversDown:topMoversDown.slice(0,10),
   droppedTop3List,newTop3List
  };
 }

 // ==========================================================================
 // 2. STANDARDIZED KPI SYSTEM (Section 2)
 // ==========================================================================
 function computeExpectedProgress(baselineVal,targetVal,quarter,scanDate){
  // Expected progress is ONLY defined when scanDate falls inside 2027 and within/after quarter start
  if(!scanDate||scanDate.getFullYear()<2027)return {value:null,pctOfTarget:null,status:'baseline',label:'Kỳ nền (Baseline)',reason:'Kỳ đo nền trước khi bắt đầu Q1/2027 — chưa tính tiến độ kỳ vọng trong quý.'};
  const qStart=new Date(2027,quarter*3,1);
  const qEnd=new Date(2027,quarter*3+3,0);
  if(scanDate<qStart)return {value:null,pctOfTarget:null,status:'pre_quarter',label:'Chưa vào Q'+(quarter+1),reason:'Kỳ đo diễn ra trước thời điểm bắt đầu Q'+(quarter+1)+'/2027.'};
  if(scanDate>=qEnd)return {value:targetVal,pctOfTarget:100,status:'quarter_closed',label:'Cuối Q'+(quarter+1),reason:'Đã hết thời hạn Q'+(quarter+1)+', đối chiếu trực tiếp mục tiêu cuối quý.'};
  const totalDays=Math.max(1,(qEnd-qStart)/86400000);
  const elapsedDays=Math.max(0,(scanDate-qStart)/86400000);
  const ratio=Math.min(1,elapsedDays/totalDays);
  const base=Number.isFinite(baselineVal)?baselineVal:0;
  const exp=round1(base+ratio*(targetVal-base));
  return {value:exp,pctOfTarget:targetVal?round1(100*exp/targetVal):null,ratio:round1(ratio*100),status:'in_quarter',label:'Kỳ vọng '+Math.round(ratio*100)+'% Q'+(quarter+1),reason:'Nội suy tuyến tính từ mốc nền theo tỷ lệ ngày đã trôi qua trong quý.'};
 }

 function computeKpiSystem(D,P,quarter,periodResult){
  const a=D.rank,meas=doneCount(a),total=a.length,z=D.focus.map(i=>a[i]),q=quarter;
  const scanDt=parseVnDate(D.when);
  const isBaselineOnly=!periodResult.hasComparison&&(!scanDt||scanDt.getFullYear()<2027);

  const c3=hit(a,3).length,c5=hit(a,5).length,c10=hit(a,10).length,f3=hit(z,3).length;
  const vAll=vol(a),v3=vol(hit(a,3)),v5=vol(hit(a,5)),v10=vol(hit(a,10));
  const sov3=vAll?round1(100*v3/vAll):NaN,sov5=vAll?round1(100*v5/vAll):NaN,sov10=vAll?round1(100*v10/vAll):NaN;

  const base3=periodResult.baseline?periodResult.baseline.top3:c3;
  const base5=periodResult.baseline?periodResult.baseline.top5:c5;
  const base10=periodResult.baseline?periodResult.baseline.top10:c10;
  const baseSov3=periodResult.baseline?periodResult.baseline.sov3:sov3;

  const mkKpi=(key,label,unit,baseline,actual,target,denom,delta,expObj)=>{
   const ratePct=denom?round1(100*actual/denom):NaN;
   const achievementPct=target?round1(100*actual/target):NaN;
   const gap=Math.max(0,round1(target-actual));
   let paceStatus='baseline',paceLabel='Kỳ nền (Baseline)';
   if(!isBaselineOnly&&expObj&&Number.isFinite(expObj.value)){
    if(actual>=target){paceStatus='achieved';paceLabel='Đạt KPI';}
    else if(actual>=expObj.value*0.95){paceStatus='on_track';paceLabel='Đúng tiến độ kỳ vọng';}
    else if(actual>=expObj.value*0.80){paceStatus='watch';paceLabel='Cần bám sát';}
    else{paceStatus='behind';paceLabel='Chậm hơn kỳ vọng';}
   }else if(actual>=target){paceStatus='achieved';paceLabel='Đạt KPI';}
   return {key,label,unit,baseline,actual,denom,ratePct,target,achievementPct,gap,delta,expected:expObj,paceStatus,paceLabel};
  };

  const exp3=computeExpectedProgress(base3,P.counts[0][q],q,scanDt);
  const exp5=computeExpectedProgress(base5,P.counts[1][q],q,scanDt);
  const exp10=computeExpectedProgress(base10,P.counts[2][q],q,scanDt);
  const expYear=scanDt&&scanDt.getFullYear()>=2027?computeExpectedProgress(baseSov3,60,3,scanDt):{value:null,status:'baseline',label:'Kỳ nền (Baseline)',reason:'Mục tiêu cả năm 2027 — đang ở kỳ đo nền.'};

  const top3=mkKpi('top3','Từ khóa Top 3','key',base3,c3,P.counts[0][q],total,periodResult.top3Delta,exp3);
  const top5=mkKpi('top5','Từ khóa Top 5','key',base5,c5,P.counts[1][q],total,periodResult.top5Delta,exp5);
  const top10=mkKpi('top10','Từ khóa Top 10','key',base10,c10,P.counts[2][q],total,periodResult.top10Delta,exp10);
  const focus46=mkKpi('focus46','KPI thúc đẩy Top 3','key',f3,f3,46,46,null,{value:null,status:isBaselineOnly?'baseline':'annual',label:isBaselineOnly?'Kỳ nền (Baseline)':'Đích cả năm',reason:'Cam kết cả năm 2027 cho 46 từ khóa thương mại trọng điểm.'});
  const sovTop3=mkKpi('sov3','Thị phần SOV Top 3 (theo SV)','đ%',baseSov3,sov3,60,100,periodResult.sov3Delta,expYear);
  const sovTop10=mkKpi('sov10','Thị phần SOV Top 10 (theo SV)','đ%',periodResult.baseline?periodResult.baseline.sov10:sov10,sov10,90,100,periodResult.sov10Delta,expYear);

  return {
   quarter:q,qLabel:'Q'+(q+1),scanDay:D.when||'',isBaselineOnly,measured:meas,total,
   yearTargets:{top3:P.counts[0][3],top5:P.counts[1][3],top10:P.counts[2][3],focus46:46,sov3:60,sov10:90},
   top3,top5,top10,focus46,sovTop3,sovTop10,
   raw:{c3,c5,c10,f3,vAll,v3,v5,v10,sov3,sov5,sov10}
  };
 }

 // ==========================================================================
 // 3. SOV & COMPETITIVE BENCHMARK GATE (Section 3)
 // ==========================================================================
 function calcSovMetric(rows,n,col=5){
  const meas=doneCount(rows,col);
  const totalSv=vol(rows);
  const missingSvCount=rows.filter(r=>!(num(r[4])>0)).length;
  const hitRows=hit(rows,n,col);
  const hitSv=vol(hitRows);
  return {
   topN:n,measured:meas,total:rows.length,hitCount:hitRows.length,
   hitSv,totalSv,missingSvCount,
   sovPct:meas&&totalSv?round1(100*hitSv/totalSv):NaN
  };
 }

 function computeSovAndCompetitive(D,P,pdfSovData){
  const all=D.rank;
  const old205=all.filter(r=>r[3]!=='Mới 2027').map(r=>r[0]==='laptop doanh nghiệp'?r.map((v,i)=>i===4?0:v):r);
  const methodDesc='SOV = ∑Search Volume từ khóa đạt Top N / ∑Search Volume tập từ khóa theo dõi. Đây là thị phần theo lượng tìm kiếm (Volume-weighted SOV), KHÔNG phải thị phần traffic thực tế.';

  // Live 250-key competitor benchmark check (5-criteria compatibility gate)
  const siteMetrics=P.sites.map((name,i)=>{
   const col=i?11+i:5,meas=doneCount(all,col);
   return {
    name,ours:i===0,measured:meas,coveragePct:round1(100*meas/all.length),
    s3:calcSovMetric(all,3,col),s5:calcSovMetric(all,5,col),s10:calcSovMetric(all,10,col)
   };
  });
  const liveCompsReady=siteMetrics.filter(s=>!s.ours&&s.coveragePct>=80);
  const canBenchmarkLive=liveCompsReady.length>0;

  const benchmarkGate={
   canBenchmarkLive,
   criteria:[
    {name:'Cùng tập từ khóa (250 key)',ok:canBenchmarkLive,detail:canBenchmarkLive?'250/250 khớp':'Đối thủ chưa đo trên bộ 250 key'},
    {name:'Cùng kỳ đo ('+(D.when||'—')+')',ok:canBenchmarkLive,detail:canBenchmarkLive?D.when:'Mốc tham chiếu cũ là 19/12/2026'},
    {name:'Cùng thiết bị (Desktop)',ok:true,detail:'Desktop'},
    {name:'Cùng khu vực (Việt Nam)',ok:true,detail:'Google VN'},
    {name:'Cùng công thức SOV theo SV',ok:true,detail:'∑SV Top N / ∑SV tập theo dõi'}
   ],
   warning:canBenchmarkLive?'':'Chưa có dữ liệu đối thủ trên bộ 250 từ khóa ngày '+(D.when||'31/12/2026')+'. Dữ liệu 19/12/2026 (205 từ khóa) là DỮ LIỆU THAM CHIẾU — không so sánh trực tiếp hoặc tính tăng trưởng với bộ 250 từ khóa.'
  };

  const refRows=(pdfSovData||[]).map(([name,t3,t5,t10],i)=>({
   name:i===0?'LAPTOPS.VN':name,t3,t5,t10,ours:i===0
  })).sort((a,b)=>b.t3-a.t3);

  return {
   methodDesc,
   dataset250:{
    label:'Bộ 250 từ khóa ('+(D.when||'31/12/2026')+')',count:all.length,totalSv:vol(all),
    missingSvCount:all.filter(r=>!(num(r[4])>0)).length,
    s3:calcSovMetric(all,3),s5:calcSovMetric(all,5),s10:calcSovMetric(all,10)
   },
   dataset205Weekly:{
    label:'Bộ 205 từ khóa báo cáo tuần',count:old205.length,totalSv:vol(old205),
    s3:calcSovMetric(old205,3),s5:calcSovMetric(old205,5),s10:calcSovMetric(old205,10)
   },
   siteMetrics,
   liveCompsReady,
   benchmarkGate,
   reference205:{
    isReferenceOnly:true,
    date:'19/12/2026',
    keywordCount:205,
    statusBadge:'Dữ liệu tham chiếu · 19/12/2026 · 205 key',
    note:'Nguồn: Trang 9 PDF Kế hoạch 2027 (205 từ khóa, khác tập từ khóa & kỳ đo so với bộ 250 từ khóa 31/12/2026). Không tính chênh lệch tăng trưởng giữa 2 bộ.',
    rows:refRows
   }
  };
 }

 // ==========================================================================
 // 4. GEO & AI VISIBILITY SEPARATION (Section 4)
 // ==========================================================================
 function computeGeoAndAio(D,P,getFaqFn,periodResult){
  // System 1: AIO Keyword Visibility (250 keywords, T01..T12)
  const latestAioMonthIdx=Math.max(0,Array.from({length:12},(_,m)=>m).findLastIndex(m=>(D.aioByKey||[]).some(r=>r[m])));
  const vals=(D.aioByKey||[]).map((r,idx)=>({idx,v:r[latestAioMonthIdx]||'',r:D.rank[idx]}));
  const measuredList=vals.filter(x=>Boolean(x.v));
  const unmeasuredCount=vals.length-measuredList.length;
  const both=measuredList.filter(x=>x.v==='Cả hai').length;
  const citeOnly=measuredList.filter(x=>x.v==='Trích').length;
  const mentionOnly=measuredList.filter(x=>x.v==='Nhắc').length;
  const noAppear=measuredList.filter(x=>x.v==='Chỉ AIO');
  const noAio=measuredList.filter(x=>x.v==='Không AIO').length;
  const hasAio=measuredList.length-noAio;
  const visible=both+citeOnly+mentionOnly;
  const cited=both+citeOnly;
  const mentioned=both+mentionOnly;
  const top3WithoutAio=noAppear.filter(x=>goal(3,x.r[5])).sort((a,b)=>(num(b.r[4])||0)-(num(a.r[4])||0));
  const kpiWithoutAio=noAppear.filter(x=>x.r[11]==='Top 3');

  const aioKeywords={
   system:'AIO Keyword Visibility (Bộ 250 từ khóa)',
   monthIndex:latestAioMonthIdx,monthLabel:'T0'+(latestAioMonthIdx+1),
   total:vals.length,measured:measuredList.length,unmeasured:unmeasuredCount,
   hasAio,noAio,
   aioPresenceRate:measuredList.length?round1(100*hasAio/measuredList.length):NaN,
   visible,visibleInAioRate:hasAio?round1(100*visible/hasAio):NaN,
   mentioned,brandMentionRate:hasAio?round1(100*mentioned/hasAio):NaN,
   cited,citationRate:hasAio?round1(100*cited/hasAio):NaN,
   both,bothRate:hasAio?round1(100*both/hasAio):NaN,
   citeOnly,mentionOnly,
   aioGapCount:noAppear.length,aioGapRate:hasAio?round1(100*noAppear.length/hasAio):NaN,
   aioGapSv:sum(noAppear.map(x=>num(x.r[4])||0)),
   top3WithoutAioCount:top3WithoutAio.length,top3WithoutAio,
   kpiWithoutAioCount:kpiWithoutAio.length,
   hasHistory:periodResult.hasAioComparison,
   delta:periodResult.aioDelta,
   scopeNote:'Đo trên 250 từ khóa Google Search (T0'+(latestAioMonthIdx+1)+'). Không so sánh với KPI GEO 60% Q2 (áp dụng riêng cho bộ 20 prompt). Mới có '+(periodResult.aioPeriods.length||1)+' kỳ đo nên chưa xác nhận tăng/giảm hiện diện.'
  };

  // System 2: GEO Prompt Visibility (20 KPI Prompts + 10 Tracking Prompts, 3 platforms)
  const kpiPrompts=D.prompts.slice(0,20);
  const allPrompts=D.prompts;
  const lastPeriodIdx=Array.from({length:24},(_,i)=>i).findLastIndex(i=>allPrompts.some(r=>r.slice(2+i*3,5+i*3).some(Boolean)));
  const hasPromptData=lastPeriodIdx>=0;
  const off=hasPromptData?2+3*lastPeriodIdx:2;
  const evalChan=(list,cIdx)=>{
   const valsC=list.map(r=>r[off+cIdx]).filter(Boolean);
   const appeared=valsC.filter(v=>v!=='Không');
   const mentions=valsC.filter(v=>['Nhắc','Cả hai'].includes(v));
   const cites=valsC.filter(v=>['Trích','Cả hai'].includes(v));
   const notAppeared=valsC.filter(v=>v==='Không');
   return {
    measured:valsC.length,unmeasured:list.length-valsC.length,
    appeared:appeared.length,notAppeared:notAppeared.length,
    mentions:mentions.length,citations:cites.length,
    appearRate:valsC.length?round1(100*appeared.length/valsC.length):NaN,
    state:valsC.length===0?'Chưa đo':appeared.length===0?'Đã đo — Không xuất hiện':'Có xuất hiện'
   };
  };
  const faqDoneKpi=kpiPrompts.filter((r,i)=>(getFaqFn?getFaqFn(i,r[1]):r[1])==='Có').length;
  const faqDoneAll=allPrompts.filter((r,i)=>(getFaqFn?getFaqFn(i,r[1]):r[1])==='Có').length;
  const chAio=evalChan(kpiPrompts,0),chAiMode=evalChan(kpiPrompts,1),chChatGpt=evalChan(kpiPrompts,2);
  const totalMeasuredTurns=chAio.measured+chAiMode.measured+chChatGpt.measured;
  const totalCitations=chAio.citations+chAiMode.citations+chChatGpt.citations;
  const totalMentions=chAio.mentions+chAiMode.mentions+chChatGpt.mentions;

  const geoPrompts={
   system:'GEO Prompt Visibility (Bộ 20 Prompt KPI + 10 Theo dõi)',
   totalPrompts:allPrompts.length,kpiPromptCount:kpiPrompts.length,
   hasData:hasPromptData,
   periodIndex:hasPromptData?lastPeriodIdx:null,
   periodLabel:hasPromptData?'Tháng '+(1+Math.floor(lastPeriodIdx/2))+' đợt '+(1+lastPeriodIdx%2):'Chưa đo (chờ đợt đo nền đầu tiên)',
   channels:{aio:chAio,aiMode:chAiMode,chatGpt:chChatGpt},
   totalMeasuredTurns,totalPossibleTurns:60,totalMentions,totalCitations,
   faqDoneKpi,faqDoneAll,
   kpiTargets:{
    q1:{aio:'Đo nền',aiMode:'Đo nền',chatGpt:'Đo nền',citations:'Đo nền',faq:8},
    q2:{aio:12,aiMode:8,chatGpt:6,citations:6,faq:20},
    q3:{aio:14,aiMode:10,chatGpt:8,citations:10,faq:20},
    q4:{aio:16,aiMode:12,chatGpt:10,citations:14,faq:20}
   }
  };

  return {aioKeywords,geoPrompts};
 }

 // ==========================================================================
 // 5. UPGRADED CANNIBALIZATION & URL TARGETING ENGINE (Section 6)
 // ==========================================================================
 function computeCannibalization(D,P,contentData,structureData,localState){
  const hubInbound=new Map();
  if(contentData&&!contentData.error){
   (contentData.hubAudit||[]).forEach(h=>hubInbound.set(normPath(h.url||h.path),h.inboundLinks||0));
  }
  const liveCatSet=new Set();
  if(structureData&&!structureData.error&&structureData.liveTree){
   const walk=n=>{if(!n)return;if(n.url)liveCatSet.add(normPath(n.url));(n.children||[]).forEach(walk);};
   walk(structureData.liveTree);
  }
  const focusSet=new Set(D.focus);
  const statusOverrides=(localState&&localState.cannStatus)||{};

  const items=[];
  const excludedInvalid=[];

  D.rank.forEach((r,idx)=>{
   const rawTu=String(r[9]||'').trim(),rawLu=String(D.scan[idx]?.[0]||'').trim();
   const validTu=isValidTargetUrl(rawTu),validLu=isValidLiveUrl(rawLu);
   if(!validTu){
    if(rawLu)excludedInvalid.push({idx,kw:r[0],rawTu:rawTu||'(trống)',liveUrl:rawLu,reason:'URL đích chưa hợp lệ hoặc chưa tạo — phân loại sang Thiếu Landing Page, không tính Cannibalization.'});
    return;
   }
   if(!validLu)return;
   const tuPath=normPath(rawTu),luPath=normPath(rawLu);
   if(!tuPath||!luPath||tuPath===luPath)return;

   const isFocus=focusSet.has(idx);
   const sv=num(r[4])||0,rk=num(r[5]);
   const tType=pageTypeOf(r),lType=liveUrlType(luPath);
   const inboundToTarget=hubInbound.has(tuPath)?hubInbound.get(tuPath):null;
   const targetInLiveTree=liveCatSet.size?liveCatSet.has(tuPath):null;

   // Evidence-based 5-type classification (NEVER blind "Cannibalization"!)
   // Note: single-period scan has no URL alternation history yet
   let type='Wrong Ranking URL';
   let typeLabel='Sai URL xếp hạng';
   let secondaryTag='';
   const evidenceParts=['Kỳ đo '+(D.when||'31/12/26')+' (1 mốc đơn): Google xếp hạng '+luPath+' thay vì URL mục tiêu '+tuPath+'.'];

   const isBlogVsCommercial=(lType==='Blog'&&tType!=='Blog')||(tType==='Blog'&&lType!=='Blog');
   const isParentChildOverlap=(tType==='Cate'&&lType==='Cate'&&(tuPath.startsWith(luPath)||luPath.startsWith(tuPath)||r[1].toLowerCase().includes('dell')));

   if(isBlogVsCommercial){
    type='Suspected Cannibalization';
    typeLabel='Nghi ngờ Cannibalization';
    secondaryTag='Search Intent Mismatch';
    evidenceParts.push('Lệch loại trang ('+lType+' đang xếp hạng thay cho '+tType+').');
    if(inboundToTarget!==null)evidenceParts.push('URL đích hiện mới có '+inboundToTarget+' internal link từ blog.');
    evidenceParts.push('Chưa đủ bằng chứng khẳng định Cannibalization (cần đối chiếu GSC & ≥2 kỳ đo URL).');
   }else if(isParentChildOverlap&&targetInLiveTree!==false){
    type='Suspected Cannibalization';
    typeLabel='Nghi ngờ Cannibalization';
    evidenceParts.push('Hai danh mục cùng nhánh ('+luPath+' vs '+tuPath+') cạnh tranh truy vấn.');
    evidenceParts.push('Mới ghi nhận trên 1 kỳ đo — chưa có bằng chứng đảo URL qua nhiều kỳ.');
   }else if(lType==='Products'&&tType==='Cate'){
    type='Wrong Ranking URL';
    typeLabel='Sai URL xếp hạng';
    secondaryTag='Search Intent Mismatch';
    evidenceParts.push('Trang sản phẩm ('+luPath+') đang xếp hạng thay cho danh mục đích ('+tuPath+').');
   }else{
    type='Wrong Ranking URL';
    typeLabel='Sai URL xếp hạng';
    evidenceParts.push('URL xếp hạng ('+lType+') khác URL mục tiêu ('+tType+'), cần rà soát mức độ phù hợp trang đích.');
   }

   // Safe, evidence-based action (NEVER suggest 301 redirect without proof!)
   let action='';
   let owner='Content / SEO';
   if(isBlogVsCommercial){
    action='Kiểm tra GSC (Queries/Pages) cho 2 URL; gắn internal link anchor chính xác từ bài '+luPath+' trỏ về '+tuPath+' và tối ưu H1/nội dung thương mại trên URL đích (không redirect khi chưa đủ bằng chứng).';
   }else if(isParentChildOverlap){
    action='Kiểm tra GSC phân tách truy vấn giữa '+luPath+' và '+tuPath+'; làm rõ H1, mô tả dòng đời và liên kết nội bộ từ danh mục cha sang danh mục con đích.';
   }else if(lType==='Products'&&tType==='Cate'){
    action='Kiểm tra danh mục đích '+tuPath+' đã có đủ sản phẩm & index sạch chưa; tăng liên kết breadcrumb/internal link từ trang SP về danh mục đích.';
    owner='Content, Dev';
   }else{
    action='Đối chiếu GSC & ý định tìm kiếm thực tế của truy vấn trước khi quyết định tối ưu trang đích hoặc điều chỉnh Target URL trong bộ tracking.';
   }

   const kpiImpact=isFocus?'Cao (KPI 46 Top 3)':r[2]==='Có'?'Trung bình (KPI Target)':'Thấp (Mở rộng)';
   const impactRank=isFocus?0:r[2]==='Có'?1:2;
   const st=statusOverrides[keyOf(r[0])]||'Chưa xử lý';

   items.push({
    idx,keyword:r[0],cluster:r[1],cat:r[10],isFocus,
    rankingUrl:rawLu,rankingPath:luPath,rankingType:lType,
    targetUrl:rawTu,targetPath:tuPath,targetType:tType,
    sv,rank:Number.isFinite(rk)?rk:999,rankLabel:Number.isFinite(rk)?'#'+rk:String(r[5]||'—'),
    type,typeLabel,secondaryTag,kpiImpact,impactRank,
    evidence:evidenceParts.join(' '),
    recommendedAction:action,owner,status:st
   });
  });

  items.sort((a,b)=>a.impactRank-b.impactRank||b.sv-a.sv);
  const byType={
   wrongUrl:items.filter(x=>x.type==='Wrong Ranking URL'),
   suspected:items.filter(x=>x.type==='Suspected Cannibalization'),
   confirmed:items.filter(x=>x.type==='Confirmed Cannibalization'),
   alternation:items.filter(x=>x.type==='URL Alternation'),
   intentMismatch:items.filter(x=>x.secondaryTag==='Search Intent Mismatch'||x.type==='Search Intent Mismatch')
  };
  const focusItems=items.filter(x=>x.isFocus);
  return {
   items,focusItems,byType,excludedInvalid,
   totalCount:items.length,focusCount:focusItems.length,
   totalSv:sum(items.map(x=>x.sv)),focusSv:sum(focusItems.map(x=>x.sv)),
   confirmedCount:byType.confirmed.length,alternationCount:byType.alternation.length,
   mapByIdx:new Map(items.map(x=>[x.idx,x]))
  };
 }

 // ==========================================================================
 // 6. WEIGHTED 100-POINT SEO OPPORTUNITY SCORING ENGINE (Section 5)
 // ==========================================================================
 const SCORING_MODEL={
  totalMax:100,
  weights:[
   {key:'sv',label:'Search Volume',max:20,rule:'≥10K: 20đ · ≥3K: 16đ · ≥1K: 13đ · ≥300: 9đ · ≥100: 6đ · >0: 3đ (thiếu SV → null)'},
   {key:'rank',label:'Ranking Opportunity',max:20,rule:'Top 4–5: 20đ · Top 6–10: 16đ · Top 11–20: 12đ · Top 1–3 chưa có AIO: 10đ · Top 21–30: 8đ · Ngoài 30: 5đ'},
   {key:'kpi',label:'KPI Importance',max:25,rule:'46 KPI thúc đẩy Top 3: 25đ · KPI target=Có: 16đ · Không: 6đ (Chưa chốt → null)'},
   {key:'intent',label:'Search Intent',max:15,rule:'Danh mục thương mại (Cate): 15đ · Sản phẩm (Products): 14đ · Blog so sánh/mua hàng: 11đ · Trang thông tin: 7đ'},
   {key:'lp',label:'Landing Page Readiness',max:10,rule:'URL hợp lệ + Còn hàng: 10đ · Sai URL nhưng có trang: 6đ · Chưa có trang/URL lỗi: 3đ · Hết hàng: 2đ (thiếu Kho → null)'},
   {key:'feasibility',label:'Implementation Feasibility',max:10,rule:'Top 4–10 trang sẵn sàng: 10đ · Top 1–3 bổ sung AIO: 8đ · Sửa URL/Top 11–30: 7đ · Cần tạo trang mới: 4đ · Phụ thuộc nhập hàng: 2đ'}
  ],
  tiers:[
   {id:'P0',min:80,max:100,label:'P0 · Ưu tiên tuyệt đối (80–100đ)'},
   {id:'P1',min:60,max:79,label:'P1 · Ưu tiên cao (60–79đ)'},
   {id:'P2',min:40,max:59,label:'P2 · Cơ hội trung bình (40–59đ)'},
   {id:'P3',min:0,max:39,label:'P3 · Theo dõi / Duy trì (<40đ)'}
  ]
 };

 function computeOpportunityScores(D,P,cannResult){
  const focusSet=new Set(D.focus);
  const scored=[];

  D.rank.forEach((r,idx)=>{
   const svRaw=num(r[4]),hasSv=Number.isFinite(svRaw)&&svRaw>0,sv=hasSv?svRaw:0;
   const rkRaw=num(r[5]),hasRk=measured(r[5]),rk=Number.isFinite(rkRaw)?rkRaw:999;
   const isFocus=focusSet.has(idx);
   const validTu=isValidTargetUrl(r[9]);
   const stockStr=String(r[8]||'').trim();
   const isOos=/hết hàng/i.test(stockStr);
   const isNoPage=!validTu||/chưa có trang/i.test(stockStr);
   const isInfo=/thông tin/i.test(stockStr);
   const hasStockInfo=Boolean(stockStr)||isNoPage;
   const cann=cannResult.mapByIdx.get(idx)||null;
   const aioV=D.aioByKey?.[idx]?.[0]||'';
   const top3NoAio=goal(3,r[5])&&aioV==='Chỉ AIO';
   const pType=pageTypeOf(r);

   const missing=[];
   const reasons=[];

   // 1. Search Volume (20)
   let svPts=null;
   if(!hasSv){missing.push('Thiếu Search Volume');}
   else{
    svPts=sv>=10000?20:sv>=3000?16:sv>=1000?13:sv>=300?9:sv>=100?6:3;
    if(sv>=10000)reasons.push('Search Volume lớn ('+sv.toLocaleString('vi-VN')+'/tháng)');
    else if(sv>=1000)reasons.push('Search Volume khá ('+sv.toLocaleString('vi-VN')+'/tháng)');
   }

   // 2. Ranking Opportunity (20)
   let rkPts=null;
   if(!hasRk){missing.push('Chưa đo thứ hạng');}
   else if(rk>=4&&rk<=5){rkPts=20;reasons.push('Đang Top 4–5 (#'+rk+'), sát ngưỡng vào Top 3');}
   else if(rk>=6&&rk<=10){rkPts=16;reasons.push('Đang Top 6–10 (#'+rk+'), cần thúc đẩy lên Top 3');}
   else if(rk>=11&&rk<=20){rkPts=12;reasons.push('Đang Trang 2 (#'+rk+'), tiềm năng bứt phá Trang 1');}
   else if(rk>=21&&rk<=30){rkPts=8;reasons.push('Đang Trang 3 (#'+rk+')');}
   else if(top3NoAio){rkPts=10;reasons.push('Đã Top 3 (#'+rk+') nhưng chưa hiện diện trong AIO');}
   else if(goal(3,r[5])){rkPts=2;}
   else{rkPts=5;if(isFocus)reasons.push('Chưa vào Top 30 — khoảng trống lớn cho nhóm KPI');}

   // 3. KPI Importance (25)
   let kpiPts=null;
   if(isFocus){kpiPts=25;reasons.push('Thuộc nhóm 46 KPI thúc đẩy Top 3');}
   else if(r[2]==='Có'){kpiPts=16;reasons.push('Nằm trong danh mục KPI target');}
   else if(r[2]==='Chưa chốt'){missing.push('Chưa chốt KPI target');}
   else{kpiPts=6;}

   // 4. Search Intent (15) — derived from verified target type & stock/content class
   let intentPts=11,intentLabel='Thương mại / Tư vấn';
   if(isInfo){intentPts=7;intentLabel='Thông tin';}
   else if(pType==='Cate'){intentPts=15;intentLabel='Danh mục thương mại';}
   else if(pType==='Products'){intentPts=14;intentLabel='Sản phẩm / Mua hàng';}
   else{intentPts=11;intentLabel='Review / So sánh mua hàng';}

   // 5. Landing Page Readiness (10)
   let lpPts=null;
   if(!hasStockInfo){missing.push('Thiếu trạng thái kho/trang đích');}
   else if(isNoPage){lpPts=3;reasons.push('Thiếu trang đích hợp lệ ('+(r[9]||'trống')+')');}
   else if(isOos){lpPts=2;reasons.push('Sản phẩm đang Hết hàng — cản trở chuyển đổi');}
   else if(cann){lpPts=6;reasons.push(cann.typeLabel+' ('+cann.rankingPath+' vs '+cann.targetPath+')');}
   else{lpPts=10;}

   // 6. Implementation Feasibility (10)
   let feasPts=null;
   if(!hasRk||!hasStockInfo){if(hasRk&&!hasStockInfo)missing.push('Chưa đủ dữ liệu đánh giá độ khả thi kho');}
   else if(isOos){feasPts=2;}
   else if(isNoPage){feasPts=4;}
   else if(rk>=4&&rk<=10&&!cann){feasPts=10;reasons.push('Khả thi cao: đã có trang đích sẵn sàng & tồn kho tốt');}
   else if(top3NoAio){feasPts=8;reasons.push('Khả thi tốt: đã Top 3, có thể bổ sung FAQ/Entity cho AIO');}
   else if(cann||(rk>=11&&rk<=30)){feasPts=7;}
   else if(goal(3,r[5])){feasPts=5;}
   else{feasPts=5;}

   const comps=[
    {key:'sv',pts:svPts,max:20},
    {key:'rank',pts:rkPts,max:20},
    {key:'kpi',pts:kpiPts,max:25},
    {key:'intent',pts:intentPts,max:15},
    {key:'lp',pts:lpPts,max:10},
    {key:'feasibility',pts:feasPts,max:10}
   ];
   const earned=sum(comps.map(c=>c.pts==null?0:c.pts));
   const maxAvailable=sum(comps.map(c=>c.pts==null?0:c.max));
   const incomplete=missing.length>0;

   // Exclude already-achieved Top 3 keys WITHOUT AIO gap/URL issue from "active growth opportunities"
   const isMaintenance=goal(3,r[5])&&!top3NoAio&&!cann&&!isNoPage&&!isOos;
   const tier=earned>=80?'P0':earned>=60?'P1':earned>=40?'P2':'P3';

   // Segment tags (all 7 required segments from Section 5)
   const segments=[];
   if(rk>=4&&rk<=5)segments.push('top4_5');
   if(rk>=6&&rk<=10)segments.push('top6_10');
   if(rk>=11&&rk<=30)segments.push('top11_30');
   if(isFocus&&sv>=1000&&!goal(3,r[5]))segments.push('highSvKpi');
   if(isNoPage)segments.push('missingLp');
   if(cann)segments.push('wrongUrl');
   if(top3NoAio)segments.push('top3NoAio');

   scored.push({
    idx,keyword:r[0],cluster:r[1],cat:r[10],isFocus,
    sv,hasSv,rank:rk,rankLabel:Number.isFinite(rkRaw)?'#'+rkRaw:(r[5]==='n/a'?'Ngoài 30':'Chưa đo'),
    targetUrl:r[9]||'',stock:stockStr,aio:aioV,intentLabel,
    score:earned,maxAvailable,incomplete,missingFields:missing,tier,isMaintenance,
    breakdown:{sv:svPts,rank:rkPts,kpi:kpiPts,intent:intentPts,lp:lpPts,feasibility:feasPts},
    reasons:reasons.length?reasons:['Theo dõi định kỳ theo cụm '+r[1]],
    segments,cann
   });
  });

  const actionable=scored.filter(x=>!x.isMaintenance).sort((a,b)=>b.score-a.score||b.sv-a.sv);
  const byTier={
   P0:actionable.filter(x=>x.tier==='P0'),
   P1:actionable.filter(x=>x.tier==='P1'),
   P2:actionable.filter(x=>x.tier==='P2'),
   P3:actionable.filter(x=>x.tier==='P3')
  };
  const seg=id=>scored.filter(x=>x.segments.includes(id)).sort((a,b)=>b.score-a.score||b.sv-a.sv);
  const segments={
   top4_5:seg('top4_5'),
   top6_10:seg('top6_10'),
   top11_30:seg('top11_30'),
   highSvKpi:seg('highSvKpi'),
   missingLp:seg('missingLp'),
   wrongUrl:seg('wrongUrl'),
   top3NoAio:seg('top3NoAio')
  };

  return {
   model:SCORING_MODEL,
   all:scored,
   byIdx:new Map(scored.map(x=>[x.idx,x])),
   actionable,
   incompleteCount:scored.filter(x=>x.incomplete).length,
   byTier,
   segments
  };
 }

 // ==========================================================================
 // 7. MULTI-DIMENSIONAL TOPIC CLUSTER INTELLIGENCE (Section 7)
 // ==========================================================================
 function computeTopicClusterIntelligence(D,P,contentData,structureData,oppResult,cannResult){
  const hasCc=Boolean(contentData&&!contentData.error&&contentData.clusters?.length);
  const ccById=new Map((hasCc?contentData.clusters:[]).map(c=>[c.id,c]));
  const subTargets=new Map(P.groups.filter(g=>!g[6]&&!g[0].startsWith('Tổng')).map(g=>[g[0],{t3:g[2],t5:g[3],t10:g[4],main:g[5]}]));

  // Group all 250 keywords into Topic Cluster IDs
  const kwByCluster=new Map();
  D.rank.forEach((r,idx)=>{
   const cid=SUB_TO_CC_ID[r[1]]||'other';
   if(!kwByCluster.has(cid))kwByCluster.set(cid,[]);
   kwByCluster.get(cid).push({r,idx});
  });

  const baseList=CC_FALLBACK_META.map(meta=>{
   const cc=ccById.get(meta.id)||null;
   const entries=kwByCluster.get(meta.id)||[];
   const rows=entries.map(x=>x.r);
   const totalKeys=rows.length;
   const meas=doneCount(rows);
   const c3=hit(rows,3).length,c10=hit(rows,10).length;
   const top3Pct=meas?round1(100*c3/meas):NaN;
   const top10Pct=meas?round1(100*c10/meas):NaN;
   const svTot=vol(rows);
   const sov3=svTot?round1(100*vol(hit(rows,3))/svTot):NaN;

   // Weighted official SOV Top 3 target from P.groups sub-clusters mapped here
   let wTargetNum=0,wTargetDen=0;
   const subNames=[...new Set(rows.map(r=>r[1]))];
   subNames.forEach(sn=>{
    const stg=subTargets.get(sn);
    const sRows=rows.filter(r=>r[1]===sn);
    const sSv=vol(sRows);
    if(stg&&sSv>0){wTargetNum+=stg.t3*sSv;wTargetDen+=sSv;}
   });
   const sovTarget=wTargetDen?round1(wTargetNum/wTargetDen):null;
   const kpiGapSov=(Number.isFinite(sov3)&&Number.isFinite(sovTarget))?round1(Math.max(0,sovTarget-sov3)):null;

   // Focus 46 keys inside this cluster
   const focusEntries=entries.filter(x=>x.r[11]==='Top 3');
   const focusGap=focusEntries.filter(x=>!goal(3,x.r[5])).length;

   // Landing page coverage
   const validLpCnt=rows.filter(r=>isValidTargetUrl(r[9])&&!/chưa có trang/i.test(r[8]||'')).length;
   const lpCoveragePct=totalKeys?round1(100*validLpCnt/totalKeys):null;
   const missingLpCnt=totalKeys-validLpCnt;
   const oosCnt=rows.filter(r=>/hết hàng/i.test(r[8]||'')).length;

   // Wrong URL / Suspected Cannibal inside cluster
   const urlIssues=entries.filter(x=>cannResult.mapByIdx.has(x.idx)).length;

   // AIO Visibility strictly on this cluster's tracked keywords
   const aioVals=entries.map(x=>D.aioByKey?.[x.idx]?.[0]||'').filter(Boolean);
   const aioHas=aioVals.filter(v=>v!=='Không AIO').length;
   const aioVis=aioVals.filter(v=>['Cả hai','Trích','Nhắc'].includes(v)).length;
   const aioVisPct=aioHas?round1(100*aioVis/aioHas):null;

   // Content & Internal Link coverage from content-cluster.json (NOT raw competitor article count!)
   const livePosts=cc?cc.livePosts:null;
   const targetPosts=cc?cc.targetPosts:null;
   const contentCovPct=(cc&&cc.targetPosts>0)?round1(Math.min(100,100*cc.livePosts/cc.targetPosts)):null;
   const contentGap=cc?cc.gapNeeded:null;
   const ilCoveragePct=cc?(cc.livePosts>0?round1(100*cc.linkedOwnHub/cc.livePosts):(cc.targetPosts>0?0:null)):null;
   const inboundToHubs=cc?cc.inboundToHubs:null;
   const zeroHubs=cc?cc.zeroHubs:0;
   const redirPosts=cc?cc.redirPosts:0;
   const techIssues=urlIssues+missingLpCnt+oosCnt+zeroHubs+redirPosts;

   // Multi-dimensional Priority Score (KPI Gap + Commercial SV + Technical/LP/IL Health + AIO + Content Coverage)
   // Explicitly does NOT judge quality by competitor post count!
   let pScore=0;
   const reasons=[];
   const actions=[];
   if(focusGap>0){pScore+=Math.min(30,focusGap*4);reasons.push('Còn '+focusGap+'/'+focusEntries.length+' key KPI thúc đẩy chưa Top 3');}
   if(kpiGapSov>0){pScore+=Math.min(25,Math.round(kpiGapSov*0.45));if(kpiGapSov>=25)reasons.push('Khoảng cách SOV Top 3: -'+kpiGapSov.toLocaleString('vi-VN')+'đ% so với đích');}
   if(svTot>=50000)pScore+=15;else if(svTot>=20000)pScore+=11;else if(svTot>=5000)pScore+=7;
   if(urlIssues>0){pScore+=Math.min(12,urlIssues*4);reasons.push(urlIssues+' key sai URL/nghi ngờ Cannibal');actions.push('Chuẩn hóa URL đích & internal link cho '+urlIssues+' key lệch URL');}
   if(missingLpCnt>0){pScore+=Math.min(10,missingLpCnt*3);reasons.push(missingLpCnt+' key thiếu landing page hợp lệ');actions.push('Tạo/chuẩn hóa URL đích cho '+missingLpCnt+' key thiếu trang');}
   if(zeroHubs>0||redirPosts>0){pScore+=Math.min(8,(zeroHubs+redirPosts)*2);if(zeroHubs)actions.push('Bơm internal link vào '+zeroHubs+' Hub đang 0 link');if(redirPosts)actions.push('Sửa link 301 trong '+redirPosts+' bài');}
   if(ilCoveragePct!==null&&ilCoveragePct<80){pScore+=6;reasons.push('Phủ internal link về Hub mới '+ilCoveragePct.toLocaleString('vi-VN')+'%');actions.push('Gắn link thân bài trỏ đúng Hub cụm');}
   if(contentGap>0){pScore+=Math.min(10,contentGap*1.5);if(meta.id==='chinh-hang'){pScore+=22;reasons.push('Cụm chiến lược Chính hãng đang 0/'+targetPosts+' bài (ưu tiên Q1)');}actions.push('Bổ sung '+contentGap+' bài phủ intent còn thiếu');}
   if(aioVisPct!==null&&aioHas>=5&&aioVisPct<35){pScore+=6;reasons.push('Hiện diện AIO cụm mới '+aioVisPct.toLocaleString('vi-VN')+'% ('+aioVis+'/'+aioHas+')');actions.push('Thêm khối FAQ & bảng so sánh trên Hub cụm cho AIO');}
   if(!actions.length)actions.push('Duy trì thứ hạng Top 3 & theo dõi định kỳ');

   pScore=Math.min(100,Math.round(pScore));
   const priority=pScore>=65?'P0':pScore>=40?'P1':'P2';

   return {
    id:meta.id,name:cc?cc.name:meta.name,short:cc?cc.short:meta.short,group:meta.group,
    totalKeys,measured:meas,top3Count:c3,top10Count:c10,top3Pct,top10Pct,
    searchVolume:svTot,sovActual:sov3,sovTarget,kpiGapSov,
    focusTotal:focusEntries.length,focusGap,
    contentCoveragePct:contentCovPct,livePosts,targetPosts,contentGap,
    ilCoveragePct,inboundToHubs,zeroHubs,
    lpCoveragePct,missingLpCnt,oosCnt,
    aioHas,aioVis,aioVisPct,
    urlIssues,redirPosts,techIssues,
    priorityScore:pScore,priority,
    reasons:reasons.length?reasons:['Ổn định, chưa phát hiện khoảng trống lớn'],
    actions,
    compLeader:cc&&cc.leaderName?cc.leaderName+' ('+cc.leaderCount+' bài — tham khảo, không dùng làm tiêu chuẩn chấm điểm)':'',
    subClusters:subNames
   };
  }).sort((a,b)=>b.priorityScore-a.priorityScore||b.searchVolume-a.searchVolume);

  return {
   clusters:baseList,
   hasContentData:hasCc,
   topPriority:baseList[0]||null,
   p0Count:baseList.filter(c=>c.priority==='P0').length,
   p1Count:baseList.filter(c=>c.priority==='P1').length
  };
 }

 // ==========================================================================
 // 8. DEDUPLICATED IMPACT-BASED SEO ALERT ENGINE (Section 9)
 // ==========================================================================
 function computeAlertEngine(D,P,kpiSys,oppResult,cannResult,clusterResult,periodResult,tasks,localNews,contentData){
  const alerts=[];
  // 0. User-pinned breaking news
  (localNews||[]).forEach(n=>alerts.push({
   id:'news:'+n.id,kind:'news',priority:n.level==='urgent'?'P0':n.level==='warn'?'P1':'P2',
   level:n.level||'urgent',tag:n.level==='info'?'Thông báo':n.level==='warn'?'Lưu ý':'Tin nóng',
   title:n.title,problem:n.title,evidence:n.body||'Thông báo ghim nội bộ.',kpiImpact:'Điều hành team',
   nextAction:n.body||'Xem chỉ đạo ghim.',detail:n.body||'',meta:n.at||'',custom:!!n.custom,newsId:n.id,affectedKeys:[]
  }));

  // Track claimed KPI keywords to avoid double-counting root causes across alerts
  const claimedKeyIdx=new Set();

  // 1. Rank drops >= 3 (ONLY when >=2 compatible periods exist!)
  if(periodResult.hasComparison&&periodResult.topMoversDown.filter(x=>x.diff<=-3).length){
   const drops=periodResult.topMoversDown.filter(x=>x.diff<=-3);
   const dropSv=sum(drops.map(x=>x.sv));
   drops.forEach(x=>claimedKeyIdx.add(x.idx));
   alerts.push({
    id:'eng:drop:'+drops.length,kind:'auto',priority:'P0',level:'urgent',tag:'Tụt hạng',
    title:drops.length+' từ khóa giảm ≥ 3 bậc ('+Math.round(dropSv/100)/10+'K SV)',
    problem:drops.length+' từ khóa suy giảm từ 3 bậc trở lên giữa kỳ '+periodResult.latest.day+' và '+periodResult.prev.day+'.',
    evidence:drops.slice(0,4).map(x=>x.kw+' ('+x.oldV+'→'+x.curV+')').join(', '),
    kpiImpact:'Ảnh hưởng trực tiếp KPI Top 3 & SOV Top 3.',
    nextAction:'Kiểm tra thay đổi Onpage, index và SERP đối thủ cho nhóm tụt hạng.',
    detail:drops.slice(0,4).map(x=>x.kw+' ('+x.diff+')').join(', '),
    jump:'drop3',affectedKeys:drops.map(x=>x.idx)
   });
  }

  // 2. Dropped out of Top 3 (ONLY when >=2 compatible periods exist!)
  if(periodResult.hasComparison&&periodResult.droppedTop3>0){
   const list=periodResult.droppedTop3List;
   alerts.push({
    id:'eng:drop3:'+list.length,kind:'auto',priority:'P0',level:'urgent',tag:'Rớt Top 3',
    title:list.length+' từ khóa rớt khỏi Top 3 so với kỳ trước',
    problem:list.length+' từ khóa vừa rời khỏi Top 3 trong kỳ đo '+periodResult.latest.day+'.',
    evidence:list.slice(0,4).map(x=>x.kw+' (#'+x.oldV+'→#'+x.curV+')').join(', '),
    kpiImpact:'Giảm trực tiếp số từ khóa đạt KPI Top 3 ('+kpiSys.qLabel+').',
    nextAction:'Rà soát nhanh URL đích, tồn kho và bài đối thủ vượt lên.',
    detail:list.slice(0,4).map(x=>x.kw).join(', '),
    jump:'drop3',affectedKeys:list.map(x=>x.idx)
   });
  }

  // 3. Confirmed Cannibalization (only if multi-URL evidence exists)
  if(cannResult.confirmedCount>0){
   const conf=cannResult.byType.confirmed;
   conf.forEach(x=>claimedKeyIdx.add(x.idx));
   alerts.push({
    id:'eng:cann-conf:'+conf.length,kind:'auto',priority:'P0',level:'urgent',tag:'Cannibal xác nhận',
    title:conf.length+' từ khóa xác nhận Cannibalization đa URL',
    problem:'Phát hiện cạnh tranh nội bộ có bằng chứng giữa nhiều URL trên cùng truy vấn.',
    evidence:conf.slice(0,3).map(x=>x.keyword+' ('+x.rankingPath+' ↔ '+x.targetPath+')').join(', '),
    kpiImpact:'Phân tán tín hiệu xếp hạng của nhóm KPI.',
    nextAction:'Hợp nhất intent hoặc điều chỉnh internal link/canonical theo bằng chứng GSC.',
    detail:conf.slice(0,3).map(x=>x.keyword).join(', '),
    jump:'cannibal',affectedKeys:conf.map(x=>x.idx)
   });
  }

  // 4. Wrong Ranking URL / Suspected Cannibalization on KPI 46 (filtered strictly on valid URLs!)
  if(cannResult.focusCount>0){
   const fList=cannResult.focusItems;
   fList.forEach(x=>claimedKeyIdx.add(x.idx));
   alerts.push({
    id:'eng:wrongurl:'+fList.length,kind:'auto',priority:'P0',level:'urgent',tag:'Sai URL',
    title:fList.length+' key KPI sai URL / nghi ngờ Cannibal ('+(Math.round(cannResult.focusSv/100)/10).toLocaleString('vi-VN')+'K SV)',
    problem:fList.length+' từ khóa trong nhóm 46 KPI đang xếp hạng bằng URL khác URL mục tiêu (Tổng bộ 250 key: '+cannResult.totalCount+' key có URL hợp lệ; 0 ca xác nhận Cannibalization do mới có 1 kỳ đo).',
    evidence:fList.slice(0,4).map(x=>x.keyword+' ('+x.rankLabel+': '+x.rankingPath+' ≠ '+x.targetPath+')').join('; '),
    kpiImpact:'Ảnh hưởng trực tiếp 46 KPI thúc đẩy Top 3 & SOV Top 3 ('+cannResult.focusSv.toLocaleString('vi-VN')+' SV/tháng).',
    nextAction:'Kiểm tra GSC phân tách truy vấn, bơm internal link từ URL đang rank về URL mục tiêu và chuẩn hóa intent trang đích (không redirect khi chưa đủ bằng chứng).',
    detail:fList.slice(0,3).map(x=>x.keyword+' ('+x.rankLabel+')').join(', ')+' · 0 xác nhận Cannibal (1 kỳ đo)',
    jump:'cannibal',affectedKeys:fList.map(x=>x.idx)
   });
  }

  // 5. Missing / Invalid Target Landing Pages (ALL 11 real cases, not just 1!)
  const missingLp=oppResult.segments.missingLp;
  if(missingLp.length){
   const blankCnt=D.rank.filter(r=>!String(r[9]||'').trim()).length;
   const invalidCnt=D.rank.filter(r=>String(r[9]||'').trim()&&!isValidTargetUrl(r[9])).length;
   const missSv=sum(missingLp.map(x=>x.sv));
   missingLp.forEach(x=>claimedKeyIdx.add(x.idx));
   alerts.push({
    id:'eng:missinglp:'+missingLp.length,kind:'auto',priority:'P0',level:'urgent',tag:'Thiếu / Lỗi URL đích',
    title:missingLp.length+' từ khóa chưa có Landing Page hoặc URL đích lỗi',
    problem:missingLp.length+' từ khóa thiếu URL đích hợp lệ ('+blankCnt+' ô trống, '+invalidCnt+' URL ghi "n/a" hoặc chứa ghi chú chưa tạo trang).',
    evidence:missingLp.slice(0,4).map(x=>x.keyword+' ['+(x.targetUrl||'trống')+']').join(', '),
    kpiImpact:'Không thể theo dõi chuẩn trang đích & ảnh hưởng '+missSv.toLocaleString('vi-VN')+' SV/tháng.',
    nextAction:'Rà soát bộ 11 từ khóa: tạo trang đích hoặc cập nhật đúng URL danh mục trên Google Sheet.',
    detail:blankCnt+' trống · '+invalidCnt+' sai định dạng ('+missingLp.slice(0,3).map(x=>x.keyword).join(', ')+')',
    jump:'missing_lp',affectedKeys:missingLp.map(x=>x.idx)
   });
  }

  // 6. High-SV KPI (>=10K) outside Top 3 — DEDUPLICATED from Wrong URL so no double-counting!
  const allBigMiss=D.focus.map(i=>({idx:i,r:D.rank[i],sv:num(D.rank[i][4])||0})).filter(x=>x.sv>=10000&&!goal(3,x.r[5]));
  const dedupBigMiss=allBigMiss.filter(x=>!claimedKeyIdx.has(x.idx));
  const overlapBig=allBigMiss.length-dedupBigMiss.length;
  if(dedupBigMiss.length){
   const svDedup=sum(dedupBigMiss.map(x=>x.sv));
   dedupBigMiss.forEach(x=>claimedKeyIdx.add(x.idx));
   alerts.push({
    id:'eng:bigkpi:'+dedupBigMiss.length,kind:'auto',priority:'P1',level:'warn',tag:'KPI ≥10K ngoài Top 3',
    title:dedupBigMiss.length+' key KPI ≥10K SV ngoài Top 3 ('+(Math.round(svDedup/100)/10).toLocaleString('vi-VN')+'K SV'+(overlapBig?' · +'+overlapBig+' đã tính ở Sai URL':'')+')',
    problem:dedupBigMiss.length+' từ khóa KPI thương mại lớn đang đúng URL nhưng chưa vào Top 3'+(overlapBig?' (đã loại trừ '+overlapBig+' key trùng với cảnh báo Sai URL để không đếm lặp)':'')+'.',
    evidence:dedupBigMiss.map(x=>x.r[0]+' ('+(x.r[5]==='n/a'?'Ngoài 30':'#'+x.r[5])+', '+x.sv.toLocaleString('vi-VN')+' SV)').join(', '),
    kpiImpact:'Chiếm '+(Math.round(1000*svDedup/Math.max(1,kpiSys.raw.vAll))/10)+'% tổng SV bộ 250 key — quyết định lớn tới SOV Top 3.',
    nextAction:'Ưu tiên tối ưu Hub đích, internal link từ bài vệ tinh và nội dung so sánh theo Action Plan Q1.',
    detail:dedupBigMiss.map(x=>x.r[0]+' (#'+x.r[5]+')').join(', ')+(overlapBig?' · không đếm lặp '+overlapBig+' key Sai URL':''),
    jump:'big_kpi_miss',affectedKeys:dedupBigMiss.map(x=>x.idx)
   });
  }

  // 7. Out-of-stock impacting product keywords
  const oos=D.rank.map((r,idx)=>({idx,r,sv:num(r[4])||0})).filter(x=>/hết hàng/i.test(x.r[8]||''));
  if(oos.length){
   const oosSv=sum(oos.map(x=>x.sv));
   alerts.push({
    id:'eng:stock:'+oos.length,kind:'auto',priority:'P1',level:'warn',tag:'Tồn kho SP',
    title:oos.length+' từ khóa sản phẩm đang Hết hàng ('+oosSv.toLocaleString('vi-VN')+' SV)',
    problem:oos.length+' từ khóa sản phẩm có trạng thái Hết hàng, làm giảm tỷ lệ chuyển đổi và độ phù hợp trang đích.',
    evidence:oos.slice(0,4).map(x=>x.r[0]+' (#'+(x.r[5]||'—')+')').join(', '),
    kpiImpact:'Ảnh hưởng nhóm từ khóa Products và hiệu quả giữ hạng danh mục Dell/ThinkPad.',
    nextAction:'Phối hợp Kho cập nhật hàng có sẵn hoặc điều hướng gợi ý model thay thế trên trang SP.',
    detail:oos.slice(0,4).map(x=>x.r[0]).join(', '),
    jump:'stock_issue',affectedKeys:oos.map(x=>x.idx)
   });
  }

  // 8. Critical Content Gap & Internal Link Issues (from live content-cluster.json)
  if(contentData&&!contentData.error&&contentData.summary){
   const cs=contentData.summary;
   const critCl=(contentData.clusters||[]).filter(c=>c.status==='critical');
   if(critCl.length){
    alerts.push({
     id:'eng:cgap:'+critCl.length,kind:'auto',priority:'P1',level:'warn',tag:'Content Gap',
     title:critCl.length+' cụm chủ đề thiếu độ phủ nội dung nghiêm trọng',
     problem:critCl.length+' cụm chiến lược chưa đạt độ phủ nội dung hỗ trợ Hub mục tiêu.',
     evidence:critCl.map(c=>c.short+' ('+c.livePosts+'/'+c.targetPosts+' bài)').join(', '),
     kpiImpact:'Thiếu bài vệ tinh nuôi sức mạnh cho Hub Chính hãng, Dell Pro 2026 & Precision.',
     nextAction:'Triển khai theo danh sách bài gợi ý ưu tiên P0 trong trang Content & Link.',
     detail:critCl.map(c=>c.short+' '+c.livePosts+'/'+c.targetPosts).join(', '),
     href:'#content-actions',affectedKeys:[]
    });
   }
   const ilIssuesCount=(cs.redirectLinks||0)+(cs.postsMissingHub||0)+(cs.brokenLinks||0);
   if(ilIssuesCount>0){
    alerts.push({
     id:'eng:ilink:'+ilIssuesCount,kind:'auto',priority:'P1',level:'warn',tag:'Internal Link',
     title:cs.postsMissingHub+' bài thiếu link Hub · '+cs.redirectLinks+' link 301',
     problem:'Phát hiện bài viết chưa trỏ liên kết nội bộ về Hub cụm và link chuyển hướng 301 trong thân bài.',
     evidence:'Crawl 190 bài live: '+cs.postsMissingHub+' bài thiếu Hub, '+cs.redirectLinks+' link 301, '+cs.brokenLinks+' link 404.',
     kpiImpact:'Giảm hiệu quả truyền sức mạnh nội bộ về các Hub thương mại KPI.',
     nextAction:'Mở bảng Action Content & Link để sửa 7 link 301 và bổ sung link Hub thủ công.',
     detail:cs.postsMissingHub+' thiếu Hub · '+cs.redirectLinks+' link 301 · 0 link 404',
     href:'#content-actions',affectedKeys:[]
    });
   }
  }

  // 9. AIO Visibility Decline (fires ONLY when >=2 AIO periods confirm actual drop!)
  if(periodResult.hasAioComparison&&periodResult.aioDelta<=-3){
   alerts.push({
    id:'eng:aiodrop',kind:'auto',priority:'P1',level:'warn',tag:'Suy giảm AIO',
    title:'Hiện diện Google AI Overviews giảm '+Math.abs(periodResult.aioDelta)+'đ% so với tháng trước',
    problem:'Tỷ lệ LAPTOPS.VN xuất hiện trong AIO trên bộ 250 từ khóa giảm '+Math.abs(periodResult.aioDelta)+' điểm %.',
    evidence:'So sánh 2 kỳ AIO liên tiếp trên cùng tập 250 từ khóa.',
    kpiImpact:'Ảnh hưởng độ phủ thương hiệu và lượt trích dẫn trên AI Search.',
    nextAction:'Rà soát nhóm từ khóa mất trích dẫn để cập nhật bảng cấu hình, giá & FAQ.',
    detail:'Giảm '+Math.abs(periodResult.aioDelta)+'đ% so với tháng trước',
    href:'#aioKeys',affectedKeys:[]
   });
  }

  // 10. Important SEO Tasks Overdue or Due Soon (<= 14 days from current time)
  const nowMs=Date.now();
  const overdue=[],dueSoon=[];
  (tasks||[]).forEach(r=>{
   if(r[6]==='Xong'||r[6]==='Done')return;
   const dt=parseVnDate(r[5]);if(!dt)return;
   const diffDays=(dt.getTime()-nowMs)/86400000;
   if(diffDays<0)overdue.push(r);
   else if(diffDays<=14)dueSoon.push(r);
  });
  if(overdue.length||dueSoon.length){
   const isOver=overdue.length>0;
   const list=isOver?overdue:dueSoon;
   alerts.push({
    id:'eng:tasks:'+overdue.length+':'+dueSoon.length,kind:'auto',
    priority:isOver?'P0':'P2',level:isOver?'urgent':'info',
    tag:isOver?'Quá hạn Action':'Hạn Action ≤14 ngày',
    title:isOver?overdue.length+' việc KPI SEO đã quá hạn':dueSoon.length+' việc KPI SEO đến hạn trong 14 ngày tới',
    problem:(isOver?overdue.length+' đầu việc Action Plan chưa hoàn thành quá deadline. ':dueSoon.length+' đầu việc đầu Q1 sắp tới hạn nghiệm thu. ')+'Lưu ý: hoàn thành đầu việc là tiến độ triển khai, khác với kết quả KPI thứ hạng.',
    evidence:list.slice(0,3).map(r=>'#'+r[0]+' '+r[2].slice(0,44)+' (hạn '+r[5]+')').join(' · '),
    kpiImpact:'Tác động trực tiếp lộ trình triển khai Q1/2027 (ThinkPad, Nhận diện chính hãng, GEO đo nền).',
    nextAction:'Bám sát PIC thực hiện đúng hạn trong Plan SEO T01 & Action Plan.',
    detail:list.slice(0,2).map(r=>r[2].slice(0,42)+' ('+r[5]+')').join(' · '),
    jump:'plan_soon',affectedKeys:[]
   });
  }

  return alerts;
 }

 // ==========================================================================
 // 9. ACTION PLAN ↔ SEO INTELLIGENCE TRACEABILITY (Section 11)
 // ==========================================================================
 function linkActionsToIntelligence(tasks,D,P,clusterResult,cannResult,oppResult){
  const matchCluster=groupStr=>{
   const g=keyOf(groupStr);
   if(g.includes('thinkpad'))return 'thinkpad';
   if(g.includes('xps'))return 'dell-xps';
   if(g.includes('latitude'))return 'dell-latitude';
   if(g.includes('precision'))return 'dell-precision';
   if(g.includes('dell pro')||g.includes('dell 2026'))return 'dell-pro-2026';
   if(g.includes('dell'))return 'dell-general';
   if(g.includes('chinh hang')||g.includes('chính hãng'))return 'chinh-hang';
   if(g.includes('hp'))return 'hp';
   return null;
  };
  const nextEvalPeriod=dueStr=>{
   const dt=parseVnDate(dueStr);
   if(!dt)return 'Kỳ đo cuối tháng kế tiếp';
   const evalDt=new Date(dt.getTime()+21*86400000);
   return 'Kỳ đo T'+String(evalDt.getMonth()+1).padStart(2,'0')+'/'+evalDt.getFullYear()+' (+21 ngày)';
  };
  const byId=new Map();
  const linked=(tasks||[]).map(r=>{
   const id=String(r[0]),grp=String(r[1]||''),title=String(r[2]||''),due=String(r[5]||'');
   const tl=keyOf(title+' '+grp);
   const cid=matchCluster(title)||matchCluster(grp);
   const clObj=cid?clusterResult.clusters.find(c=>c.id===cid):null;
   let kpiTarget='KPI 250 từ khóa & SOV 2027';
   let seoIssue='Thúc đẩy tăng trưởng cụm chủ đề';
   let prio='P1';
   const urls=[];
   const kws=[];

   if(tl.includes('x1 carbon')){
    kpiTarget='KPI 46 Top 3 · ThinkPad X1 (12,1K SV)';seoIssue='Sai URL / Nghi ngờ Cannibalization (Blog vs Hub)';prio='P0';
    urls.push('/lenovo-thinkpad-x1-carbon/');kws.push('thinkpad x1 carbon');
   }else if(tl.includes('/thinkpad/')){
    kpiTarget='KPI 46 Top 3 · ThinkPad tổng (38,1K SV)';seoIssue='KPI ≥10K SV ngoài Top 3 (thinkpad #24) & Hub đích';prio='P0';
    urls.push('/thinkpad/');kws.push('thinkpad','thinkpad cũ');
   }else if(tl.includes('latitude')){
    kpiTarget='KPI 46 Top 3 · Dell Latitude (90% SOV)';seoIssue='Giữ vững & mở rộng cụm Latitude + Dell Pro';prio='P1';
    urls.push('/dell-latitude/');kws.push('dell latitude');
   }else if(tl.includes('dell pro')||tl.includes('xps 2026')){
    kpiTarget='KPI 46 Top 3 · Dell 2026 & XPS';seoIssue='Sai URL (dell xps 13/14 2026) & Content Gap Dell Pro';prio='P0';
    urls.push('/dell-pro/','/dell-xps-13/','/dell-xps-14/');kws.push('dell xps 13 2026','dell pro precision 5');
   }else if(tl.includes('geo')||tl.includes('prompt')||tl.includes('faq')){
    kpiTarget='GEO Prompt Visibility (20 KPI prompt · 8 FAQ Q1)';seoIssue='Chưa có dữ liệu nền GEO 3 nền tảng & 0/20 FAQ';prio='P0';
   }else if(tl.includes('chinh hang')||tl.includes('chính hãng')||tl.includes('xach tay')||tl.includes('xách tay')){
    kpiTarget='Nhận diện Chính hãng (Entity & Hub /laptop-chinh-hang/)';seoIssue='Content Gap 0/8 bài & Entity thương hiệu';prio='P0';
    urls.push('/laptop-chinh-hang/');kws.push('laptop chính hãng');
   }else if(tl.includes('schema')||tl.includes('merchant')){
    kpiTarget='Technical SEO & Rich Results';seoIssue='Chuẩn hóa Schema danh mục / Merchant Center';prio='P1';
   }

   const item={
    id,group:grp,title,owner:r[3],start:r[4],due,status:r[6],accept:r[7],
    kpiTarget,clusterId:cid,clusterName:clObj?clObj.short:grp,
    relatedUrls:urls,relatedKeywords:kws,seoIssue,priority:prio,
    evalPeriod:nextEvalPeriod(due)
   };
   byId.set(id,item);
   return item;
  });

  const total=linked.length;
  const done=linked.filter(x=>x.status==='Xong'||x.status==='Done').length;
  const inProg=linked.filter(x=>x.status==='Đang triển khai').length;
  return {
   items:linked,byId,total,done,inProg,
   doneTaskPct:total?round1(100*done/total):0,
   separationNote:'Hoàn thành công việc (% Done Task) phản ánh tiến độ thực thi, KHÔNG đồng nghĩa đã đạt KPI thứ hạng — cần đối chiếu kỳ đo sau triển khai.'
  };
 }

 // ==========================================================================
 // 10. EXECUTIVE SEO SUMMARY GENERATOR (Section 10)
 // ==========================================================================
 function computeExecutiveSummary(kpiSys,sovComp,geoAio,oppResult,cannResult,clusterResult,alerts,actionLink){
  const qL=kpiSys.qLabel;
  const topOpp=oppResult.byTier.P0[0]||oppResult.byTier.P1[0]||oppResult.actionable[0];
  const topRisk=alerts.find(a=>a.kind==='auto'&&a.priority==='P0')||alerts.find(a=>a.kind==='auto');
  const topCl=clusterResult.topPriority;
  const p0p1Cnt=oppResult.byTier.P0.length+oppResult.byTier.P1.length;
  const p0p1Sv=sum([...oppResult.byTier.P0,...oppResult.byTier.P1].map(x=>x.sv));

  return {
   kpiStatus:kpiSys.isBaselineOnly
    ?'Kỳ nền '+kpiSys.scanDay+': đạt '+kpiSys.top3.actual+'/250 Top 3 (tỷ lệ '+kpiSys.top3.ratePct+'%; hoàn thành '+kpiSys.top3.achievementPct+'% KPI '+qL+' · '+kpiSys.top3.target+' key).'
    :'Thực tế '+kpiSys.top3.actual+'/250 Top 3 ('+kpiSys.top3.achievementPct+'% KPI '+qL+'; '+kpiSys.top3.paceLabel+').',
   kpiGap:'Khoảng cách '+qL+': '+kpiSys.top3.gap+' key Top 3 · KPI 46 thiếu '+kpiSys.focus46.gap+' key · SOV Top 3 (theo SV) '+kpiSys.sovTop3.actual+'% (cách đích năm '+kpiSys.sovTop3.gap+'đ%).',
   topOpportunity:p0p1Cnt+' cơ hội ưu tiên P0/P1 ('+(Math.round(p0p1Sv/100)/10).toLocaleString('vi-VN')+'K SV) — dẫn đầu: '+(topOpp?topOpp.keyword+' ('+topOpp.score+'đ, '+topOpp.rankLabel+')':'—')+'.',
   topRisk:topRisk?topRisk.title+' — '+topRisk.kpiImpact:'Không có rủi ro P0 nào được ghi nhận.',
   priorityCluster:topCl?topCl.short+' ('+topCl.priority+', '+topCl.priorityScore+'đ): '+topCl.reasons.slice(0,2).join('; ')+'.':'—',
   nextAction:topRisk?topRisk.nextAction:'Triển khai đầu việc đầu Q1 ('+actionLink.done+'/'+actionLink.total+' Done Task).',
   verdictTokens:[
    {label:'Kỳ nền '+kpiSys.scanDay,strong:kpiSys.top3.achievementPct+'% KPI '+qL+' (thiếu '+kpiSys.top3.gap+' key)',jump:null},
    {label:'Cơ hội P0/P1',strong:p0p1Cnt+' key ('+(Math.round(p0p1Sv/100)/10).toLocaleString('vi-VN')+'K SV)',jump:'opp_p01'},
    {label:'Cụm #1',strong:topCl?topCl.short+' ('+topCl.priority+')':'—',jump:null}
   ]
  };
 }

 // ==========================================================================
 // 11. DATA INTEGRITY & QUALITY CONTROL AUDIT (Section 12)
 // ==========================================================================
 function auditDataIntegrity(D,P,meta,contentData,structureData,kpiSys,geoAio,sovComp,cannResult,oppResult,periodResult){
  const checks=[];
  const add=(id,name,status,summary,detail='')=>checks.push({id,name,status,summary,detail});

  // 1. Duplicate keywords
  const seen=new Set(),dups=[];
  D.rank.forEach(r=>{const k=keyOf(r[0]);if(seen.has(k))dups.push(r[0]);else seen.add(k);});
  add('dup_kw','Từ khóa trùng lặp',dups.length?'error':'ok',dups.length?dups.length+' từ khóa trùng':'0 trùng lặp / '+D.rank.length+' key',dups.join(', '));

  // 2. Invalid / Missing target URLs
  const blankUrl=D.rank.filter(r=>!String(r[9]||'').trim());
  const badUrl=D.rank.filter(r=>String(r[9]||'').trim()&&!isValidTargetUrl(r[9]));
  const urlErrTotal=blankUrl.length+badUrl.length;
  add('url_valid','URL đích hợp lệ',urlErrTotal?'warn':'ok',urlErrTotal?urlErrTotal+' URL lỗi/trống ('+blankUrl.length+' trống, '+badUrl.length+' sai định dạng)':'250/250 URL hợp lệ',
   [...badUrl.map(r=>r[0]+': "'+r[9]+'"'),...blankUrl.slice(0,4).map(r=>r[0]+': (trống)')].join('; '));

  // 3. Missing component data
  const missSv=D.rank.filter(r=>!(num(r[4])>0));
  const missStock=D.rank.filter(r=>!String(r[8]||'').trim());
  add('missing_data','Dữ liệu thiếu (Missing Data)','warn',
   missSv.length+' thiếu SV · '+missStock.length+' thiếu Kho · '+(geoAio.geoPrompts.kpiPromptCount-geoAio.geoPrompts.channels.aio.measured)+'/20 prompt GEO chưa đo · '+(5-sovComp.liveCompsReady.length)+'/5 đối thủ 250 key chưa đo',
   'Thiếu SV: '+missSv.map(r=>r[0]).join(', ')+' | Điểm Opportunity của '+oppResult.incompleteCount+' key được gắn cờ "Chưa đủ dữ liệu".');

  // 4. KPI Denominators verification
  const focusOk=D.focus.length===46&&D.rank.length===250;
  add('denominators','Mẫu số KPI (Denominators)',focusOk?'ok':'error',
   focusOk?'Chuẩn: 250 tổng · 46 KPI thúc đẩy · '+geoAio.aioKeywords.hasAio+' có AIO · 20 prompt GEO KPI · 205 tuần':'Sai lệch mẫu số bộ từ khóa',
   'Tách biệt hoàn toàn AIO 250 key (mẫu số '+geoAio.aioKeywords.hasAio+' có AIO) với GEO 20 prompt.');

  // 5. Formula consistency across P.groups & monthly targets
  let grpSvMismatch=0;
  P.groups.forEach(([name,svPlan,,,, ,isCat])=>{
   const rows=name.startsWith('Tổng')?D.rank:D.rank.filter(r=>r[isCat?10:1]===name);
   if(vol(rows)!==svPlan)grpSvMismatch++;
  });
  add('formula_sync','Nhất quán công thức (Single Source)',grpSvMismatch?'error':'warn',
   grpSvMismatch?grpSvMismatch+' nhóm P.groups lệch tổng SV':'0 lệch SV ở 26 nhóm KPI · Plan 12T dùng mốc tháng tham chiếu riêng',
   'Tất cả trang dùng chung SEO_ENGINE. Lưu ý: Chỉ tiêu tháng (T03=52%, T12=70%) là mốc nội bộ khác nhẹ KPI cam kết Quý (Q1=45,2%, Q4=68,0%) — không tự ghi đè KPI cam kết.');

  // 6. Scan period integrity
  const validScanDt=!!parseVnDate(D.when);
  add('period_check','Kỳ đo & Lịch sử so sánh',!validScanDt?'error':periodResult.hasComparison?'ok':'info',
   !validScanDt?'Ngày kỳ đo không hợp lệ':periodResult.hasComparison?periodResult.periods.length+' kỳ đo tương thích ('+periodResult.latest.day+' vs '+periodResult.prev.day+')':'Mới có 1 kỳ đo đủ mẫu ('+D.when+') — chế độ Kỳ nền (Baseline)',
   periodResult.hasComparison?'Chỉ tính biến động trên '+periodResult.cohort.comparableIntersection+' key cùng mẫu.':'Không hiển thị tăng trưởng 0% hay kết luận chậm tiến độ khi chưa có kỳ đối chiếu.');

  // 7. Abnormal Search Volume
  const negSv=D.rank.filter(r=>num(r[4])<0);
  add('sv_anomaly','Search Volume bất thường',negSv.length?'error':missSv.length?'warn':'ok',
   negSv.length?negSv.length+' SV âm':missSv.length?missSv.length+' key thiếu SV (SV = trống)':'250/250 SV hợp lệ',
   missSv.length?'Các key thiếu SV: '+missSv.map(r=>r[0]).join(', '):'Tổng SV bộ 250 key = '+vol(D.rank).toLocaleString('vi-VN')+'.');

  // 8. Invalid Rank States
  const badRank=D.rank.filter(r=>{const v=r[5];return v!==''&&v!=null&&keyOf(v)!=='n/a'&&!(Number.isInteger(num(v))&&num(v)>=1&&num(v)<=100);});
  add('rank_state','Trạng thái thứ hạng hợp lệ',badRank.length?'error':'ok',
   badRank.length?badRank.length+' giá trị thứ hạng lỗi':kpiSys.measured+'/'+D.rank.length+' giá trị hợp lệ (1–100 hoặc n/a)',
   badRank.slice(0,5).map(r=>r[0]+':'+r[5]).join(', '));

  // 9. Reference data freshness
  const refAgeDays=parseVnDate('19/12/2026')?Math.max(0,Math.round((Date.now()-parseVnDate('19/12/2026').getTime())/86400000)):null;
  add('ref_freshness','Dữ liệu tham chiếu cũ','warn',
   'SOV đối thủ 19/12/2026 (205 key'+(refAgeDays!=null?' · '+refAgeDays+' ngày trước':'')+') — chỉ tham chiếu',
   'Cấu trúc web crawl '+(structureData?.updated||'30/12/2026')+' · Content & Link crawl '+(contentData?.generatedLabel||'31/12/2026')+'.');

  // 10. Dashboard vs Google Sheets sync status
  const srcMode=(meta&&meta.sourceMode)||'static';
  const localOvCnt=(meta&&meta.localOverrideCount)||0;
  add('sheet_sync','Đồng bộ Dashboard ↔ Google Sheets',srcMode==='live'?(localOvCnt?'warn':'ok'):'info',
   srcMode==='live'?'Đang dùng dữ liệu Live Apps Script ('+(D.stepsSource||'Action Plan')+')'+(localOvCnt?' · '+localOvCnt+' thay đổi cục bộ':''):'Đang đọc bản tĩnh report.json (chờ đồng bộ Apps Script)',
   'Mốc đồng bộ dữ liệu: '+(D.at?new Date(D.at).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh'}):'—'));

  const errorCount=checks.filter(c=>c.status==='error').length;
  const warnCount=checks.filter(c=>c.status==='warn').length;
  const okCount=checks.filter(c=>c.status==='ok').length;
  return {checks,total:checks.length,okCount,warnCount,errorCount};
 }

 // ==========================================================================
 // MASTER ANALYZE ENTRYPOINT (Single Source of Truth Snapshot)
 // ==========================================================================
 function analyze(ctx){
  const {D,P,quarter=0,pdfSovData=[],contentData=null,structureData=null,tasks=[],localNews=[],localState={},getFaqFn=null,meta={}}=ctx;
  const periods=computePeriodMovements(D,P);
  const kpi=computeKpiSystem(D,P,quarter,periods);
  const sovComp=computeSovAndCompetitive(D,P,pdfSovData);
  const geoAio=computeGeoAndAio(D,P,getFaqFn,periods);
  const cannibal=computeCannibalization(D,P,contentData,structureData,localState);
  const opportunities=computeOpportunityScores(D,P,cannibal);
  const clusters=computeTopicClusterIntelligence(D,P,contentData,structureData,opportunities,cannibal);
  const alerts=computeAlertEngine(D,P,kpi,opportunities,cannibal,clusters,periods,tasks,localNews,contentData);
  const actions=linkActionsToIntelligence(tasks,D,P,clusters,cannibal,opportunities);
  const summary=computeExecutiveSummary(kpi,sovComp,geoAio,opportunities,cannibal,clusters,alerts,actions);
  const qc=auditDataIntegrity(D,P,meta,contentData,structureData,kpi,geoAio,sovComp,cannibal,opportunities,periods);
  return {kpi,sovComp,geoAio,opportunities,cannibal,clusters,periods,alerts,actions,summary,qc};
 }

 const API={
  analyze,
  isValidTargetUrl,isValidLiveUrl,normPath,pageTypeOf,parseVnDate,dateKey,
  calcSovMetric,SCORING_MODEL,SUB_TO_CC_ID
 };
 if(typeof module!=='undefined'&&module.exports)module.exports=API;
 if(root)root.SEO_ENGINE=API;
 if(typeof globalThis!=='undefined')globalThis.SEO_ENGINE=API;
})(typeof window!=='undefined'?window:globalThis);
