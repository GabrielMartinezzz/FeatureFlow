export function date(s:string|null|undefined){return s?new Date(s.length===10?s+'T12:00:00':s).toLocaleDateString('pt-PT'):'Sem prazo definido'}
