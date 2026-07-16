"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { templateApi, generateApi, noticeApi } from "@/lib/api";
import type { NoticeTemplate } from "@/lib/types";
import { CATEGORY_CONFIG } from "@/lib/types";

type Step = "template" | "form" | "preview";

export default function NewNoticePage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>("template");
  const [templates, setTemplates] = useState<NoticeTemplate[]>([]);
  const [selected, setSelected] = useState<NoticeTemplate | null>(null);
  const [variables, setVariables] = useState<Record<string, string>>({});
  const [content, setContent] = useState("");
  const [title, setTitle] = useState("");
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [category, setCategory] = useState("");

  useEffect(() => { templateApi.list(category || undefined).then(r => setTemplates(r.items)).catch(() => {}); }, [category]);

  const select = (t: NoticeTemplate) => {
    setSelected(t);
    const init: Record<string, string> = {};
    t.variables.forEach(v => { init[v.name] = ""; });
    setVariables(init); setTitle(t.title); setContent(""); setError(null); setStep("form");
  };

  const handleGenerate = async () => {
    if (!selected) return;
    setGenerating(true); setError(null);
    try {
      const r = await generateApi.generate({ template_id: selected.id, variables });
      setContent(r.content_zh); setStep("preview");
    } catch (e) { setError(e instanceof Error ? e.message : "生成失敗"); }
    finally { setGenerating(false); }
  };

  const handleSave = async (submit = false) => {
    if (!title.trim() || !content.trim()) return;
    setSubmitting(true); setError(null);
    try {
      const n = await noticeApi.create({ title: title.trim(), content_zh: content.trim(), template_id: selected?.id });
      if (submit) await noticeApi.submit(n.id);
      router.push(`/dashboard/wendy/notices/${n.id}`);
    } catch (e) { setError(e instanceof Error ? e.message : "提交失敗"); }
    finally { setSubmitting(false); }
  };

  return (
    <>
      <section style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
        <div>
          <p style={{ margin: "0 0 4px", color: "#a55b2a", fontSize: 13, fontWeight: 700 }}>WENDY / 新建通告</p>
          <h2 style={{ margin: 0, fontSize: 22 }}>新建通告</h2>
          <p style={{ margin: "4px 0 0", color: "#667085" }}>三步驟：選范本 → 填信息 → AI 生成預覽</p>
        </div>
      </section>

      {/* 步骤指示器 */}
      <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
        {[{k:"template",l:"選范本"},{k:"form",l:"填信息"},{k:"preview",l:"預覽提交"}].map((s,i)=>{
          const active=step===s.k;
          const done=(step==="form"&&s.k==="template")||(step==="preview"&&s.k!=="preview");
          return <div key={s.k} style={{display:"flex",alignItems:"center",gap:8}}>
            <div style={{width:28,height:28,display:"grid",placeItems:"center",borderRadius:"50%",fontSize:12,fontWeight:700,
              background:active?"#23675f":done?"#027a48":"#e4e7ec",color:active||done?"#fff":"#667085"}}>
              {done?"✓":i+1}
            </div>
            <span style={{fontSize:13,fontWeight:700,color:active?"#1d2939":"#667085"}}>{s.l}</span>
            {i<2&&<div style={{width:24,height:1,background:"#d8dee6"}}/>}
          </div>;
        })}
      </div>

      {step==="template"&&<>
        <div style={{display:"flex",gap:6,flexWrap:"wrap"}}>
          <button onClick={()=>setCategory("")} className="button small"
            style={{border:!category?"1px solid #23675f":"1px solid #d8dee6",background:!category?"#23675f":"#fff",color:!category?"#fff":"#667085",borderRadius:8,padding:"6px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>全部</button>
          {Object.entries(CATEGORY_CONFIG).map(([k,c])=>(
            <button key={k} onClick={()=>setCategory(k)} className="button small"
              style={{border:category===k?"1px solid #23675f":"1px solid #d8dee6",background:category===k?"#23675f":"#fff",color:category===k?"#fff":"#667085",borderRadius:8,padding:"6px 8px",fontSize:12,fontWeight:700,cursor:"pointer"}}>
              {c.icon} {c.label}
            </button>
          ))}
        </div>
        <div className="stats-grid" style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:10}}>
          {templates.map(t=>{
            const cfg=CATEGORY_CONFIG[t.category]||CATEGORY_CONFIG["其他"];
            return <button key={t.id} onClick={()=>select(t)} className="stat"
              style={{background:"#fff",border:"1px solid #d8dee6",borderRadius:8,padding:14,textAlign:"left",cursor:"pointer",boxShadow:"0 10px 30px rgba(16,24,40,0.08)"}}>
              <div style={{display:"inline-flex",width:36,height:36,placeItems:"center",background:"#f1f5f8",borderRadius:8,fontSize:16}}>{cfg.icon}</div>
              <strong style={{display:"block",marginTop:8,fontSize:14,color:"#1d2939"}}>{t.title}</strong>
              <span style={{fontSize:12,color:"#667085"}}>{t.category}</span>
              <div style={{display:"flex",gap:4,marginTop:6,flexWrap:"wrap"}}>
                {t.variables.map(v=><span key={v.name} style={{background:"#f1f5f8",borderRadius:999,padding:"2px 6px",fontSize:11,color:"#667085"}}>{v.label}</span>)}
              </div>
            </button>;
          })}
        </div>
      </>}

      {step==="form"&&selected&&<>
        <div className="panel" style={{background:"#fff",border:"1px solid #d8dee6",borderRadius:8,padding:16}}>
          <h3 style={{margin:"0 0 12px",fontSize:16}}>填寫信息 — {selected.title}</h3>
          <div style={{display:"grid",gridTemplateColumns:"repeat(2,minmax(0,1fr))",gap:12}}>
            {selected.variables.map(v=><div key={v.name} className="field" style={{display:"grid",gap:4}}>
              <label style={{color:"#344054",fontWeight:700,fontSize:13}}>{v.label}</label>
              {v.type==="select"&&v.options?
                <select value={variables[v.name]||""} onChange={e=>setVariables({...variables,[v.name]:e.target.value})}
                  style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",background:"#fff",color:"#1d2939",fontSize:13}}>
                  <option value="">請選擇</option>
                  {v.options.map(o=><option key={o} value={o}>{o}</option>)}
                </select>
              :v.type==="textarea"?
                <textarea value={variables[v.name]||""} onChange={e=>setVariables({...variables,[v.name]:e.target.value})}
                  style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",background:"#fff",color:"#1d2939",fontSize:13,minHeight:78}} rows={3}/>
              :<input type={v.type==="date"?"date":"text"} value={variables[v.name]||""} onChange={e=>setVariables({...variables,[v.name]:e.target.value})}
                style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",background:"#fff",color:"#1d2939",fontSize:13}} placeholder={`輸入${v.label}`}/>
              }
            </div>)}
          </div>
        </div>
        {error&&<div style={{border:"1px solid #fecdca",background:"#fef3f2",borderRadius:8,padding:12,color:"#b42318",fontSize:13}}>{error}</div>}
        <div className="form-actions" style={{display:"flex",gap:8}}>
          <button onClick={()=>setStep("template")} className="button" style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>返回</button>
          <button onClick={handleGenerate} disabled={generating} className="button primary"
            style={{border:"1px solid #23675f",background:"#23675f",color:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>
            {generating?"AI 生成中...":"🤖 AI 生成"}
          </button>
        </div>
      </>}

      {step==="preview"&&<>
        <div className="panel" style={{background:"#fff",border:"1px solid #d8dee6",borderRadius:8,padding:16}}>
          <div style={{display:"grid",gap:10}}>
            <div className="field" style={{display:"grid",gap:4}}>
              <label style={{color:"#344054",fontWeight:700,fontSize:13}}>通告標題</label>
              <input value={title} onChange={e=>setTitle(e.target.value)} style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",background:"#fff",color:"#1d2939",fontSize:13,fontWeight:700}}/>
            </div>
            <div className="field" style={{display:"grid",gap:4}}>
              <label style={{color:"#344054",fontWeight:700,fontSize:13}}>通告內容（可編輯）</label>
              <textarea value={content} onChange={e=>setContent(e.target.value)}
                style={{border:"1px solid #d8dee6",borderRadius:8,padding:"8px 9px",background:"#fff",color:"#1d2939",fontSize:13,lineHeight:1.6,minHeight:350,fontFamily:"'Noto Serif SC','SimSun',serif"}}/>
            </div>
          </div>
        </div>
        {error&&<div style={{border:"1px solid #fecdca",background:"#fef3f2",borderRadius:8,padding:12,color:"#b42318",fontSize:13}}>{error}</div>}
        <div className="form-actions" style={{display:"flex",gap:8}}>
          <button onClick={()=>setStep("form")} className="button" style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>返回</button>
          <button onClick={()=>handleSave(false)} disabled={submitting||!title.trim()||!content.trim()} className="button"
            style={{border:"1px solid #d8dee6",background:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>
            {submitting?"保存中...":"💾 保存草稿"}
          </button>
          <button onClick={()=>handleSave(true)} disabled={submitting||!title.trim()||!content.trim()} className="button primary"
            style={{border:"1px solid #23675f",background:"#23675f",color:"#fff",borderRadius:8,padding:"8px 11px",fontWeight:700,cursor:"pointer"}}>
            {submitting?"提交中...":"📤 提交審批"}
          </button>
        </div>
      </>}
    </>
  );
}
