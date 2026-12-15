import type { ReactNode } from "react"
export function Badge({value}:{value:string|null|undefined}){const v=value||'—';return <span className={'badge '+(/Aprovado|Concluído|Alta/.test(v)?'badge-success':/Rejeitado|Atrasad/.test(v)?'badge-danger':/Pendente|Média|desenvolvimento/.test(v)?'badge-warning':'')}>{v}</span>}
export function Panel({title,children}:{title:string,children:ReactNode}){return <section className="panel custom-panel"><div className="panel-head"><h2>{title}</h2></div><div className="panel-body">{children}</div></section>}
