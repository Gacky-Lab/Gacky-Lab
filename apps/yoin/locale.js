// Keep UI copy separate from song titles, filenames and user-named presets.
const languageButtons=[...document.querySelectorAll('[data-language]')];
const supportedLanguage=value=>value==='ja'||value==='en';
function initialLanguage(){
  const requested=new URL(location.href).searchParams.get('lang');
  if(supportedLanguage(requested))return requested;
  try{
    const saved=localStorage.getItem('fadera.language');
    if(supportedLanguage(saved))return saved;
  }catch{}
  return (navigator.languages||[navigator.language]).map(code=>code.split('-')[0].toLowerCase()).find(supportedLanguage)||'en';
}
let language=initialLanguage();
const phrase=(source,...args)=>({source,args});
function t(source,...args){
  const template=language==='en'&&Object.hasOwn(EN,source)?EN[source]:source;
  return template.replace(/\{(\d+)\}/g,(_,index)=>{
    const arg=args[index];
    return typeof arg==='object'?t(arg.source,...arg.args):String(arg);
  });
}
const staticCopy=[];
const dynamicCopy=new Map();
for(const root of document.querySelectorAll('.appFrame,#guide,#compareDialog')){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  while(walker.nextNode()){
    const node=walker.currentNode,original=node.data,key=original.trim();
    if(Object.hasOwn(EN,key))staticCopy.push(()=>{if(node.isConnected)node.data=original.replace(key,()=>t(key));});
  }
  for(const element of root.querySelectorAll('[aria-label],[placeholder]')){
    for(const attr of ['aria-label','placeholder']){
      const key=element.getAttribute(attr);
      if(key&&Object.hasOwn(EN,key))staticCopy.push(()=>element.setAttribute(attr,t(key)));
    }
  }
}
function writeCopy(id,source,...args){
  const value=typeof source==='string'?phrase(source,...args):source;
  dynamicCopy.set(id,value);
  const element=document.getElementById(id),label=t(value.source,...value.args);
  if(element.textContent!==label)element.textContent=label;
}
function literalText(id,value){
  dynamicCopy.delete(id);
  document.getElementById(id).textContent=value;
}
function renderLanguage(){
  document.documentElement.lang=language;
  staticCopy.forEach(render=>render());
  for(const [id,value] of dynamicCopy)writeCopy(id,value);
  languageButtons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.language===language)));
}
renderLanguage();
for(const button of languageButtons)button.addEventListener('click',()=>{
  language=button.dataset.language;
  try{localStorage.setItem('fadera.language',language);}catch{}
  const url=new URL(location.href);
  if(url.searchParams.has('lang')){
    url.searchParams.set('lang',language);
    try{history.replaceState(history.state,'',url);}catch{}
  }
  renderLanguage();
  refreshWorkspaceLanguage();
});
