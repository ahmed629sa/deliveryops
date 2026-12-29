import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'
const API=import.meta.env.VITE_API_URL||'http://localhost:8000'
const RES={
 employees:{label:'Employees',fields:['name','phone','role','status','salary']},
 vehicles:{label:'Vehicles',fields:['plate','model','type','status','employee_id']},
 orders:{label:'Orders',fields:['customer','address','amount','status','order_date','employee_id','vehicle_id']},
 fuel:{label:'Fuel',fields:['vehicle_id','litres','cost','fuel_date']},
 maintenance:{label:'Maintenance',fields:['vehicle_id','description','cost','service_date']},
 salaries:{label:'Salaries',fields:['employee_id','amount','month','status']},
 attendance:{label:'Attendance',fields:['employee_id','work_date','status','hours']}}
function App(){
 const [token,setToken]=useState(localStorage.getItem('token')||'')
 const [user,setUser]=useState('');const [pass,setPass]=useState('');const [msg,setMsg]=useState('')
 const [tab,setTab]=useState('dashboard');const [stats,setStats]=useState(null);const [rows,setRows]=useState([]);const [form,setForm]=useState({})
 const headers={Authorization:'Bearer '+token,'Content-Type':'application/json'}
 async function auth(mode){
   const r=await fetch(`${API}/api/auth/${mode}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:user,password:pass})})
   const d=await r.json(); if(!r.ok){setMsg(d.detail||'Error');return}
   localStorage.setItem('token',d.token);setToken(d.token);setMsg('Welcome '+d.username)}
 async function load(){
   if(!token)return
   if(tab==='dashboard'||tab==='reports'){const r=await fetch(`${API}/api/${tab==='dashboard'?'dashboard':'reports/monthly'}`,{headers});setStats(await r.json())}
   else{const r=await fetch(`${API}/api/${tab}`,{headers});setRows(await r.json())}}
 useEffect(()=>{load()},[tab,token])
 async function add(e){e.preventDefault();await fetch(`${API}/api/${tab}`,{method:'POST',headers,body:JSON.stringify(form)});setForm({});load()}
 async function del(id){await fetch(`${API}/api/${tab}/${id}`,{method:'DELETE',headers});load()}
 async function exportCsv(){const r=await fetch(`${API}/api/export/${tab}.csv`,{headers});const b=await r.blob();const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=tab+'.csv';a.click()}
 if(!token)return <main className="card"><h1>🚚 DeliveryOps</h1><p>Delivery & fleet management</p>
   <input placeholder="Username" value={user} onChange={e=>setUser(e.target.value)}/>
   <input type="password" placeholder="Password" value={pass} onChange={e=>setPass(e.target.value)}/>
   <button onClick={()=>auth('login')}>Login</button><button className="alt" onClick={()=>auth('register')}>Create account</button><p>{msg}</p></main>
 return <main>
  <header><h1>🚚 DeliveryOps</h1><button onClick={()=>{localStorage.removeItem('token');setToken('')}}>Logout</button></header>
  <nav>{['dashboard',...Object.keys(RES),'reports'].map(t=><button key={t} className={tab===t?'active':''} onClick={()=>setTab(t)}>{RES[t]?.label||t}</button>)}</nav>
  {(tab==='dashboard'||tab==='reports')&&stats&&<section className="grid">{Object.entries(stats).map(([k,v])=><div className="stat" key={k}><span>{k.replaceAll('_',' ')}</span><strong>{v}</strong></div>)}</section>}
  {RES[tab]&&<><form onSubmit={add}>{RES[tab].fields.map(f=><input key={f} placeholder={f} type={f.includes('date')?'date':['amount','cost','salary','litres','hours'].includes(f)?'number':'text'} value={form[f]||''} onChange={e=>setForm({...form,[f]:e.target.value})}/>)}<button>Add</button></form>
  <button className="alt" onClick={exportCsv}>Export CSV (opens in Excel)</button>
  <div className="table"><table><thead><tr>{rows[0]&&Object.keys(rows[0]).map(k=><th key={k}>{k}</th>)}<th></th></tr></thead>
  <tbody>{rows.map(r=><tr key={r.id}>{Object.values(r).map((v,i)=><td key={i}>{v}</td>)}<td><button onClick={()=>del(r.id)}>Delete</button></td></tr>)}</tbody></table></div></>}
 </main>}
createRoot(document.getElementById('root')).render(<App/>)
