"use client";

import { useState, useEffect } from "react";
import { templateApi } from "@/lib/api";
import type { NoticeTemplate } from "@/lib/types";
import { CATEGORY_CONFIG } from "@/lib/types";

export default function TemplatesPage() {
  const [templates, setTemplates] = useState<NoticeTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [showEditor, setShowEditor] = useState(false);
  const [edit, setEdit] = useState<Partial<NoticeTemplate>|null>(null);
  const [category, setCategory] = useState("");
  const [saving, setSaving] = useState(false);
  const [fields, setFields] = useState<{name:string;label:string;type:string;options:string}[]>([]);

  const fetch = async () => {
    setLoading(true);
    try { const r=await templateApi.list(category||undefined); setTemplates(r.items); }
    catch{}finally{setLoading(false);}
  };
  useEffect(()=>{fetch();},[category]);

  const openEditor = (t?: NoticeTemplate) => {
    if(t){setEdit({...t});setFields((t.variables||[]).map((v:any)=>({name:v.name,label:v.label,type:v.type,options:v.options?v.options.join(", "):""})));}
    else{setEdit({title:"",category:"其他",content:"",variables:[]});setFields([]);}
    setShowEditor(true);
  };

  const handleSave = async () => {
    if(!edit||!edit.title?.trim()||!edit.content?.trim()){alert("請填寫范本名稱和內容");return;}
    setSaving(true);
    try{
      const payload={title:edit.title,category:edit.category||"其他",content:edit.content,
        variables:fields.filter(f=>f.name.trim()).map(f=>({name:f.name.trim(),label:f.label.trim()||f.name.trim(),type:f.type||"text",...(f.type==="select"&&f.options.trim()?{options:f.options.split(",").map(o=>o.trim()).filter(Boolean)}:{})}))};
      if((edit as any).id) await templateApi.update((edit as any).id,payload);
      else await templateApi.create(payload);
      setShowEditor(false);fetch();
    }catch(e){alert(e instanceof Error?e.message:"保存失敗");}
    finally{setSaving(false);}
  };

  return (<>
    <section style={{display:"flex",justifyContent:"space-between",gap:12,alignItems:"center"}}>
      <div>
        <p style={{margin:"0 0 4px",color:"#a55b2a",fontSize:13,fontWeight:700}}>WENDY / 范本管理</p>
        <h2 style={{margin:0,fontSize:22}}>范本管理</h2>
        <p style={{margin:"4px 0 0",color:"#667085"}}>管理通告范本庫，共 {templates.length} 個范本</p>
      </div>
      <div style={{display:"flex",gap:8}}>
        <button onClick={()=>openEditor()} className="button primary"
          style={{border:"1px solid #23675f",background:"#23675f",color:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>＋ 新建范本</button>
      </div>
    </section>

    <div style={{display:"flex",gap:6,flexWrap:"wrap"}}>
      <button onClick={()=>setCategory("")} className="button small"
        style={{border:!category?"1px solid #23675f":"1px solid #d8dee6",background:!category?"#23675f":"#fff",color:!category?"#fff":"#667085",borderRadius:8,padding:"6px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>全部</button>
      {Object.keys(CATEGORY_CONFIG).map(k=><button key={k} onClick={()=>setCategory(k)} className="button small"
        style={{border:category===k?"1px solid #23675f":"1px solid #d8dee6",background:category===k?"#23675f":"#fff",color:category===k?"#fff":"#667085",borderRadius:8,padding:"6px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>{k}</button>)}
    </div>

    {showEditor&&edit&&<div className="panel" style={{background:"#fff",border:"2px solid #23675f",borderRadius:8,padding:16}}>
      <h3 style={{margin:"0 0 12px",fontSize:16}}>{(edit as any).id?"編輯范本":"新建范本"}</h3>
      <div style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:12,marginBottom:12}}>
        <div className="field"><label style={{color:"#344054",fontWeight:700,fontSize:13}}>范本名稱</label>
          <input value={edit.title||""} onChange={e=>setEdit({...edit,title:e.target.value})} style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",width:"100%",fontSize:13}} placeholder="考試安排通知"/></div>
        <div className="field"><label style={{color:"#344054",fontWeight:700,fontSize:13}}>分類</label>
          <select value={edit.category||"其他"} onChange={e=>setEdit({...edit,category:e.target.value})} style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",width:"100%",fontSize:13}}>
            {Object.keys(CATEGORY_CONFIG).map(k=><option key={k}>{k}</option>)}</select></div>
      </div>
      <div className="field" style={{marginBottom:12}}><label style={{color:"#344054",fontWeight:700,fontSize:13}}>范本內容<span style={{fontWeight:400,color:"#667085"}}>（使用 {'{{變量名}}'}）</span></label>
        <textarea value={edit.content||""} onChange={e=>setEdit({...edit,content:e.target.value})}
          style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",width:"100%",fontSize:13,minHeight:160,fontFamily:"monospace",lineHeight:1.5}}/></div>
      <div style={{marginBottom:12}}>
        <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:6}}>
          <span style={{color:"#344054",fontWeight:700,fontSize:13}}>變量字段</span>
          <button onClick={()=>setFields([...fields,{name:"",label:"",type:"text",options:""}])} style={{color:"#23675f",fontSize:12,fontWeight:700,border:0,background:"transparent",cursor:"pointer"}}>＋ 添加</button>
        </div>
        {fields.map((f,i)=><div key={i} style={{display:"flex",gap:6,marginBottom:4,alignItems:"center"}}>
          <input value={f.name} onChange={e=>{const u=[...fields];u[i].name=e.target.value;setFields(u);}} style={{width:80,border:"1px solid #d8dee6",borderRadius:6,padding:"4px 6px",fontSize:12}} placeholder="變量名"/>
          <input value={f.label} onChange={e=>{const u=[...fields];u[i].label=e.target.value;setFields(u);}} style={{width:100,border:"1px solid #d8dee6",borderRadius:6,padding:"4px 6px",fontSize:12}} placeholder="顯示名稱"/>
          <select value={f.type} onChange={e=>{const u=[...fields];u[i].type=e.target.value;setFields(u);}} style={{width:70,border:"1px solid #d8dee6",borderRadius:6,padding:"4px 6px",fontSize:12}}>
            <option value="text">文本</option><option value="date">日期</option><option value="select">選擇</option><option value="textarea">多行</option>
          </select>
          {f.type==="select"&&<input value={f.options} onChange={e=>{const u=[...fields];u[i].options=e.target.value;setFields(u);}} style={{width:120,border:"1px solid #d8dee6",borderRadius:6,padding:"4px 6px",fontSize:12}} placeholder="選項,逗號分隔"/>}
          <button onClick={()=>setFields(fields.filter((_,j)=>j!==i))} style={{color:"#b42318",border:0,background:"transparent",cursor:"pointer",fontSize:14}}>✕</button>
        </div>)}
      </div>
      <div className="form-actions" style={{display:"flex",gap:8}}>
        <button onClick={()=>setShowEditor(false)} className="button" style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>取消</button>
        <button onClick={handleSave} disabled={saving} className="button primary" style={{border:"1px solid #23675f",background:"#23675f",color:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>{saving?"保存中...":"💾 保存"}</button>
      </div>
    </div>}

    <div style={{display:"grid",gap:10}}>
      {loading?[1,2,3,4].map(i=><div key={i} style={{height:80,background:"#f1f5f8",borderRadius:8,animation:"pulse 1.5s infinite"}}/>)
      :templates.length===0?<div className="panel" style={{background:"#fff",border:"1px solid #d8dee6",borderRadius:8,padding:40,textAlign:"center",color:"#667085"}}><p>暫無范本</p></div>
      :templates.map(t=>{const cfg=CATEGORY_CONFIG[t.category]||CATEGORY_CONFIG["其他"];return(
        <div key={t.id} className="stat" style={{background:"#fff",border:"1px solid #d8dee6",borderRadius:8,padding:12,boxShadow:"0 10px 30px rgba(16,24,40,0.08)"}}>
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"flex-start"}}>
            <div style={{display:"flex",gap:10,alignItems:"flex-start"}}>
              <div style={{width:36,height:36,display:"grid",placeItems:"center",background:"#f1f5f8",borderRadius:8,fontSize:16}}>{cfg.icon}</div>
              <div>
                <strong style={{display:"block",fontSize:14,color:"#1d2939"}}>{t.title}</strong>
                <div style={{display:"flex",gap:4,marginTop:4,flexWrap:"wrap"}}>
                  <span className="pill" style={{background:"#eef4ff",color:"#1849a9",borderRadius:999,padding:"2px 6px",fontSize:11,fontWeight:700}}>{t.category}</span>
                  {t.variables.slice(0,4).map((v:any)=><span key={v.name} style={{background:"#f1f5f8",borderRadius:999,padding:"2px 6px",fontSize:11,color:"#667085"}}>{v.label}</span>)}
                  {t.variables.length>4&&<span style={{fontSize:11,color:"#667085"}}>+{t.variables.length-4}</span>}
                </div>
                <span style={{fontSize:12,color:"#667085",marginTop:2}}>已用 {t.usage_count} 次</span>
              </div>
            </div>
            <div style={{display:"flex",gap:4}}>
              <button onClick={()=>openEditor(t)} className="button small" style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:8,padding:"6px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>編輯</button>
              <button onClick={async()=>{if(!confirm("確定刪除？"))return;try{await templateApi.delete(t.id);fetch();}catch(e){alert("刪除失敗");}}} className="button small" style={{border:"1px solid #fecdca",background:"#fef3f2",color:"#b42318",borderRadius:8,padding:"6px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>刪除</button>
            </div>
          </div>
        </div>
      );})}
    </div>
  </>);
}
