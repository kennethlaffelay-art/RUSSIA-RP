/** Browser-side data adapter. No DB credentials or localStorage account ownership. */
export class RussiaCrmpClient {
  constructor({base='/api/crmp/v1',fetchImpl=window.fetch.bind(window)}={}) {
    this.base=base;this.fetch=fetchImpl;this.csrf=null;this.user=null;this.connected=false;this.generation=0;this.controllers=new Set();
  }
  reset(){this.generation++;for(const controller of this.controllers)controller.abort();this.controllers.clear();this.csrf=null;this.user=null;this.connected=false;}
  async request(path,{method='GET',body}={}) {
    if(!(path==='/session' && method==='POST') && !this.connected){const e=new Error('AUTH_REQUIRED');e.code='AUTH_REQUIRED';throw e;}
    const generation=this.generation;
    const controller=new AbortController();this.controllers.add(controller);
    try {
    const headers={'Accept':'application/json'};
    if(this.csrf)headers['X-Rrp-Csrf']=this.csrf;
    if(method!=='GET')headers['Content-Type']='application/json';
    const response=await this.fetch(this.base+path,{method,headers,signal:controller.signal,credentials:'same-origin',cache:'no-store',...(body===undefined?{}:{body:JSON.stringify(body)})});
    let data;try{data=await response.json();}catch{throw new Error('Сервис временно недоступен.');}
    if(generation!==this.generation){const e=new Error('AUTH_CHANGED');e.code='AUTH_CHANGED';throw e;}
    if(!response.ok){if(response.status===401 || data?.error?.code==='CSRF_REJECTED')this.reset();const error=new Error(data?.error?.code??'SERVICE_UNAVAILABLE');error.code=data?.error?.code??'SERVICE_UNAVAILABLE';error.status=response.status;throw error;}
    return data;
    }catch(error){if(generation!==this.generation && error?.code!=='CSRF_REJECTED' && error?.status!==401){const changed=new Error('AUTH_CHANGED');changed.code='AUTH_CHANGED';throw changed;}throw error;}
    finally{this.controllers.delete(controller);}
  }
  async connect(telegramWebApp=window.Telegram?.WebApp) {
    this.reset();
    const generation=this.generation;
    if(!telegramWebApp?.initData)throw new Error('Откройте приложение через Telegram.');
    // Always validate the current Telegram identity, including account switches.
    const session=await this.request('/session',{method:'POST',body:{initData:telegramWebApp.initData}});
    if(generation!==this.generation){const e=new Error('AUTH_CHANGED');e.code='AUTH_CHANGED';throw e;}
    this.csrf=session.csrf;this.user=session.user;this.connected=true;return session;
  }
  accounts(){return this.request('/accounts');}
  account(id){if(!/^[1-9][0-9]{0,9}$/.test(String(id)))throw new Error('Некорректный аккаунт.');return this.request('/accounts/'+id);}
  beginLink(){return this.request('/link-challenges',{method:'POST',body:{}});}
  linkStatus(id){return this.request('/link-challenges/'+this.challengeID(id));}
  confirmLink(id){return this.request('/link-challenges/'+this.challengeID(id)+'/confirm',{method:'POST',body:{}});}
  cancelLink(id){return this.request('/link-challenges/'+this.challengeID(id),{method:'DELETE',body:{}});}
  challengeID(id){if(typeof id!=='string'||!/^[a-f0-9]{64}$/.test(id))throw new Error('Некорректное подтверждение.');return id;}
  async logout(){const generation=this.generation;try{await this.request('/session/logout',{method:'POST',body:{}});}finally{if(generation===this.generation)this.reset();}}
}

/** Use this for all player-entered text; never inject API values with innerHTML. */
export function setGameText(element,value){element.textContent=value==null?'—':String(value);}
