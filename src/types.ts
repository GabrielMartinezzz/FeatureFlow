export type Role='user'|'product'|'project'|'dev'
export type Person={id:number,name:string,email:string,role:Role}
export type Item={id:number,code:string,title:string,description:string,author:string,author_id:number,created_at:string,status:string,priority:string|null,roadmap_order:number|null,deadline:string|null,dev_status:string,team:string,responsible:string|null}
export type History={id:number,kind:string,description:string,actor:string,created_at:string}
export type Page='dashboard'|'new'|'requests'|'detail'|'manage'|'roadmap'|'progress'|'deadlines'|'reports'|'development'
