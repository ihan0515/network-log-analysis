// 与原 Python 程序保持一致：以每条记录为窗口终点，同一秒记录全部计入。
function analyze(source, window, threshold) {
  const original = globalThis.DATASETS[source];
  if (!original || !Number.isInteger(window) || window < 1 || window > 1440 || !Number.isInteger(threshold) || threshold < 2 || threshold > 10000) throw Error('参数无效');
  const records = original.map(r => ({...r, timestamp: Date.parse(String(r['访问时间']).replace(' ', 'T')+'Z')}));
  const counts = key => { const m = new Map(); records.forEach(r => {const k=String(r[key]);m.set(k,(m.get(k)||0)+1)}); return [...m.entries()].sort((a,b)=>b[1]-a[1]); };
  const ips=counts('IP地址'),pages=counts('访问页面'),codes=counts('状态码');
  const marked=records.map(r=>{let count=0;for(const other of records){let diff=r.timestamp-other.timestamp;if(other['IP地址']===r['IP地址']&&diff>=0&&diff<=window*60000)count++}let kinds=[];if(count>=threshold)kinds.push('高频访问');if(Number(r['状态码'])>=400)kinds.push('异常状态码');const {timestamp,...plain}=r;return {...plain,'是否可疑':kinds.length>0,'可疑类型':kinds.join(' + '),'窗口内次数':count}});
  const hourMap=new Map();records.forEach(r=>{let h=Math.floor(r.timestamp/3600000)*3600000;hourMap.set(h,(hourMap.get(h)||0)+1)});const hours=[...hourMap.keys()];const hourly=[];for(let t=Math.min(...hours);t<=Math.max(...hours);t+=3600000) hourly.push({time:new Date(t).toISOString().slice(5,16).replace('T',' '),count:hourMap.get(t)||0});
  const high=marked.filter(r=>r['可疑类型'].includes('高频访问')).length,status=marked.filter(r=>r['可疑类型'].includes('异常状态码')).length,both=marked.filter(r=>r['可疑类型'].includes('高频访问')&&r['可疑类型'].includes('异常状态码')).length;
  return {total:records.length,ip_count:ips.length,marked:marked.filter(r=>r['是否可疑']).length,high,status,both,ips,pages,codes,hourly,records:marked,source};
}
if(typeof module!=='undefined')module.exports={analyze};
