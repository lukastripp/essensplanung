/* Node smoke test: independent full-page element, HA host lifecycle and actions. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const registry=new Map();
class MockElement {
  constructor(){this.isConnected=false;}
  attachShadow(){
    this.shadowRoot={innerHTML:'',addEventListener(){},querySelector(){return null;}};
    return this.shadowRoot;
  }
  dispatchEvent(event){this.lastEvent=event;}
}
class MockEvent {
  constructor(type,props){this.type=type;Object.assign(this,props);}
}
let download, uploadInput, downloadedBlob;
const preferences=new Map();
const document={
  body:{appendChild(){}},
  createElement(tag){
    if(tag==='a')return {click(){download=this.download;},remove(){}};
    if(tag==='input'){uploadInput={files:[],click(){}};return uploadInput;}
    throw new Error('Unsupported DOM element: '+tag);
  }
};
const context=vm.createContext({
  HTMLElement:MockElement,Event:MockEvent,
  customElements:{get:key=>registry.get(key),define:(key,value)=>{assert(!registry.has(key));registry.set(key,value);}},
  window:{localStorage:{getItem:key=>preferences.get(key)||null,setItem:(key,value)=>preferences.set(key,value)}},setInterval:()=>1,clearInterval:()=>{},setTimeout:()=>1,document,Blob,
  URL:{createObjectURL(blob){downloadedBlob=blob;return 'blob:test';},revokeObjectURL(){}},
  confirm:()=>true,
  FormData:class {constructor(form){this.form=form;}get(key){return this.form.values[key];}getAll(key){return this.form.values[key]||[];}has(key){return Boolean(this.form.values[key]);}}
});
const source=fs.readFileSync(path.join(__dirname,'../custom_components/essensplanung/frontend/essensplanung-panel.js'),'utf8');
vm.runInContext(source,context);vm.runInContext(source,context);
assert.equal(registry.size,1);
assert.ok(registry.has('essensplanung-panel'));
assert.equal(context.window.customCards,undefined);
const Panel=registry.get('essensplanung-panel');
assert.equal(Panel.getStubConfig,undefined);
const day='2026-12-28', slots=['breakfast','lunch','dinner'];
const fakeData={days:[{day,note:'',
  attendance:Object.fromEntries(slots.map(s=>[s,{a:true,b:true}])),
  meals:Object.fromEntries(slots.map(s=>[s,{recipe_id:null,note:'',locked:false,portions:null}]))}],
  recipes:[{id:1,name:'Tortellini-Suppe',categories:['dinner'],servings:2,calories:null,ingredients:[],instructions:'',url:'',favorite:false,archived:false,has_photo:false,history:[]},{id:2,name:'Reis',categories:['lunch'],servings:2,calories:null,ingredients:[],instructions:'',url:'',favorite:false,archived:true,has_photo:false,history:[]}],shopping:[],missing:[],settings:{person_a:'Person A',person_b:'Person B'}};
const requests=[];
const hass={callWS:async q=>{
  requests.push(q);
  if(q.action==='diagnostics')return {status:'ok',database:'essensplanung.sqlite3',sqlite_version:'3',schema:'3',checked_at:'2026-12-28T17:00:00Z',sizes:{database:4096,wal:0,shm:0},tables:[{name:'recipe',rows:2}],integrity:q.data.check?'ok':null,logs:[{level:'info',time:'2026-12-28T17:00:00Z',message:'SQLite bereit.'}]};
  if(q.action==='export_recipes')return {recipes:fakeData.recipes.filter(r=>q.data.ids.includes(r.id)).map(({id,has_photo,history,...r})=>r)};
  if(q.action==='import_recipes')return {...fakeData,notice:'Import abgeschlossen.'};
  if(q.action==='import_begin')return {token:'mock-token'};
  if(q.action==='import_chunk'){
    const chunks=requests.filter(r=>r.action==='import_chunk'&&r.data.token===q.data.token);
    return {received:chunks.reduce((n,r)=>n+Buffer.byteLength(r.data.fragment,'utf8'),0),next:q.data.index+1};
  }
  if(q.action==='import_commit')return {...fakeData,notice:'Großer Import abgeschlossen.'};
  if(q.action==='import_cancel')return {cancelled:true};

  if(q.action==='meal'){
    const {slot,recipe_ids=[],kind='meal',title='',event_type='',note='',locked=false,portions=null}=q.data;
    fakeData.days[0].meals[slot]={recipe_id:recipe_ids[0]??null,recipe_ids,kind,title,event_type,note,locked,portions};
  }
  if(q.action==='day_note'){fakeData.days[0].note=q.data.note;fakeData.days[0].note_recipes=q.data.recipes;fakeData.days[0].reminder=q.data.reminder;}
  if(q.action==='attendance_import')return {...fakeData,notice:'Anwesenheit übernommen.'};
  if(q.action==='recipe_url')return {recipe:{name:'URL-Test',categories:['dinner'],servings:2,ingredients:[],instructions:'Mischen.\nBacken.',details:{cook_minutes:30,tags:['schnell']},url:'https://example.com/recipe'}};
  if(q.action==='notify_services')return {services:['mobile_app_a','mobile_app_b']};
  if(q.action==='notify_test')return {notice:'Testnachricht übergeben.'};
  if(q.action==='settings'){
    const people=q.data.people.map((p,i)=>({...p,id:p.id||'p_'+i}));
    fakeData.settings={people};
    for(const slot of slots)fakeData.days[0].attendance[slot]=Object.fromEntries(people.filter(p=>p.active).map(p=>[p.id,fakeData.days[0].attendance[slot][p.id]??true]));
  }
  if(q.action==='shopping_item')fakeData.shopping_grouped.find(i=>i.key===q.data.key).status=q.data.status;
  if(q.action==='shopping_product')Object.assign(fakeData.shopping_grouped.find(i=>i.key===q.data.key),{category:q.data.category,stock:q.data.stock});
  if(q.action==='shopping_manual')fakeData.notice='Manuell gespeichert.';
  if(q.action==='pantry'){fakeData.pantry=[{product_key:'mehl',...q.data}];}
  if(q.action==='template'&&q.data.operation==='save')fakeData.templates=[{id:'t1',name:q.data.name}];
  if(q.action==='recurring'&&q.data.operation==='save')fakeData.recurring=[{...q.data,id:'r1'}];
  if(q.action==='kitchen_timer'&&q.data.operation==='start')fakeData.timers=[{id:'timer1',name:q.data.name,due:Date.now()/1000+60*q.data.minutes,state:'running',recipients:q.data.recipients}];
  if(q.action==='archive')fakeData.recipes.find(r=>r.id===q.data.id).archived=q.data.archived;
  if(q.action==='delete_recipe')fakeData.recipes=fakeData.recipes.filter(r=>r.id!==q.data.id);
  if(q.action==='attendance'){
    const {person,slot,home}=q.data;
    for(const s of slot?[slot]:slots)fakeData.days[0].attendance[s][person]=home;
  }
  return fakeData;
}};
(async()=>{
  const panel=new Panel();
  panel.panel={config:{}};
  panel.narrow=true;
  panel.route={prefix:'/essensplanung',path:''};
  panel.hass=hass;
  assert.equal(requests.length,0);
  panel.isConnected=true;
  panel.connectedCallback();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.length,1);
  assert.equal(requests[0].action,'get');
  assert.match(panel.shadowRoot.innerHTML,/<main class="panel-page">/);
  assert.ok(!panel.shadowRoot.innerHTML.includes('<ha-card'));
  assert.match(panel.shadowRoot.innerHTML,/Einstellungen/);
  panel.hass=hass;
  assert.equal(requests.length,1);
  await panel.click({target:{closest:()=>({dataset:{act:'menu'}})}});
  assert.equal(panel.lastEvent.type,'hass-toggle-menu');
  assert.equal(panel.lastEvent.bubbles,true);
  await panel.click({target:{closest:()=>({dataset:{act:'settings'}})}});
  assert.match(panel.shadowRoot.innerHTML,/name="person-name-0"/);
  assert.match(panel.shadowRoot.innerHTML,/mobile_app_a/);
  panel.input({target:{dataset:{personIndex:'0',field:'name'},value:'Test A'}});
  panel.input({target:{dataset:{personIndex:'1',field:'name'},value:'Test B'}});
  panel.change({target:{dataset:{personIndex:'0',field:'notify'},value:'mobile_app_a'}});
  panel.submit({preventDefault(){},target:{dataset:{form:'settings'},values:{person_a:'Test A',person_b:'Test B'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'settings');
  assert.equal(panel.person('a'),'Test A');
  assert.equal(panel.person('b'),'Test B');
  assert.equal(panel._editor,null);
  const click=(act,options={})=>panel.click({target:{closest:()=>({dataset:{act,...options}})}});
  assert.equal((panel.shadowRoot.innerHTML.match(/data-act="attendance"/g)||[]).length,6);
  assert.equal((panel.shadowRoot.innerHTML.match(/data-act="attendance-day"/g)||[]).length,2);
  await click('attendance',{day,person:'b',slot:'dinner'});
  assert.equal(requests.at(-1).action,'attendance');
  assert.equal(requests.at(-1).data.slot,'dinner');
  assert.equal(requests.at(-1).data.home,false);
  assert.equal(fakeData.days[0].attendance.breakfast.b,true);
  assert.match(panel.shadowRoot.innerHTML,/Test B · Abendessen · .*?: Unterwegs/);
  assert.match(panel.shadowRoot.innerHTML,/<span class="person-status">2\/3<\/span>/);
  await click('attendance-day',{day,person:'a'});
  assert.equal(requests.at(-1).data.slot,undefined);
  assert.equal(requests.at(-1).data.home,false);
  assert.ok(slots.every(s=>!fakeData.days[0].attendance[s].a));
  assert.equal(fakeData.days[0].attendance.lunch.b,true);
  assert.match(panel.mealCell(fakeData.days[0],'dinner'),/mealbox empty off/);
  await click('attendance-day',{day,person:'a'});
  assert.equal(requests.at(-1).data.home,true);
  assert.ok(slots.every(s=>fakeData.days[0].attendance[s].a));
  assert.equal(fakeData.days[0].attendance.dinner.b,false);
  assert.match(panel.shadowRoot.innerHTML,/Tages&shy;anwesenheit/);
  assert.match(panel.shadowRoot.innerHTML,/thead th\{border-bottom:4px solid/);
  assert.match(panel.shadowRoot.innerHTML,/data-key="help".*Anleitung.*data-key="diagnostics"/s);
  const beforeHelp=requests.length;
  await click('tab',{key:'help'});
  assert.match(panel.shadowRoot.innerHTML,/So funktioniert die Essensplanung/);
  assert.match(panel.shadowRoot.innerHTML,/Dienstplan importieren/);
  assert.match(panel.shadowRoot.innerHTML,/Diagnose, Datenschutz und Sicherung/);
  assert.equal(requests.length,beforeHelp);
  await click('tab',{key:'week'});
  const register=panel.renderLeftoverRegister({day,slot:'dinner',ids:[1],kind:'ingredient'});
  assert.match(register,/Einzelne Zutat/);
  assert.match(register,/Speichern & einplanen/);
  const leftoverForm=panel.renderLeftoverPlanning({kind:'ingredient',lot:{name:'Reis',unit:'g',available:250,ready_on:day},targetDay:'2026-12-29',targetSlot:'dinner',pool:'all',selected:0,result:{target_day:'2026-12-29',target_slot:'dinner',demand:2,available:250,choices:[{recipe_id:1,name:'Reispfanne',ingredient:'gekochter Reis',recipe_unit:'g',required:400,comparable:true,suggested_use:250,suggested_cover:250}]}});
  assert.match(leftoverForm,/Noch zuzubereiten \/ einzukaufen: 150 g/);
  assert.match(leftoverForm,/Nur Favoriten/);
  assert.match(panel.shadowRoot.innerHTML,/To-go \/ schnell/);
  assert.match(panel.shadowRoot.innerHTML,/Vorbereitung \/ Backen/);
  await click('generate');
  assert.match(panel.shadowRoot.innerHTML,/maximal eine aktiv gekochte Hauptmahlzeit/);
  assert.match(panel.shadowRoot.innerHTML,/Alltagsfrühstück darf sich wiederholen/);
  assert.match(panel.shadowRoot.innerHTML,/name="recipe_pool"/);
  panel.submit({preventDefault(){},target:{dataset:{form:'generate'},values:{recipe_pool:'rated',mode:'fill',gap:'14'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).data.recipe_pool,'rated');
  await click('generate');
  assert.match(panel.shadowRoot.innerHTML,/value="rated" selected/);
  await click('close');
  await click('tab',{key:'recipes'});
  fakeData.recipes[0].ratings={b:1};
  fakeData.recipes[0].created_at='2026-12-28T12:00:00+00:00';
  fakeData.recipes[1].created_at=null;
  await click('recipe-view',{key:'list'});
  assert.match(panel.shadowRoot.innerHTML,/<table class="recipe-list">/);
  assert.match(panel.shadowRoot.innerHTML,/Hinzugefügt am/);
  assert.match(panel.shadowRoot.innerHTML,/28\.12\.2026/);
  assert.match(panel.shadowRoot.innerHTML,/Tortellini-Suppe ★/);
  panel.change({target:{dataset:{},id:'recipe-favorites',value:'unrated'}});
  assert.match(panel.renderRecipes(),/Noch keine Rezepte in dieser Auswahl/);
  panel.change({target:{dataset:{},id:'recipe-favorites',value:'rated'}});
  assert.match(panel.renderRecipes(),/Tortellini-Suppe ★/);
  panel.change({target:{dataset:{},id:'recipe-favorites',value:'all'}});
  panel.change({target:{dataset:{},id:'recipe-added',value:'unknown'}});
  assert.match(panel.renderRecipes(),/Noch keine Rezepte in dieser Auswahl/);
  panel.change({target:{dataset:{},id:'recipe-added',value:'all'}});
  panel.change({target:{dataset:{},id:'recipe-sort',value:'newest'}});
  assert.match(panel.renderRecipeList([fakeData.recipes[1]]),/Unbekannt/);
  await click('recipe-view',{key:'cards'});
  assert.match(panel.shadowRoot.innerHTML,/<div class="recipegrid">/);
  panel.recipePool='all';
  assert.match(panel.shadowRoot.innerHTML,/JSON importieren/);
  assert.match(panel.shadowRoot.innerHTML,/JSON exportieren/);
  assert.match(panel.shadowRoot.innerHTML,/id="meal-type-filter"/);
  panel.change({target:{dataset:{},id:'meal-type-filter',value:'to_go'}});
  assert.equal(panel.mealTypeFilter,'to_go');
  assert.match(panel.shadowRoot.innerHTML,/Noch keine Rezepte in dieser Auswahl/);
  panel.change({target:{dataset:{},id:'meal-type-filter',value:'all'}});

  assert.match(panel.shadowRoot.innerHTML,/Löschen/);
  assert.match(panel.shadowRoot.innerHTML,/Archivieren/);
  await click('edit-recipe',{rid:'1'});
  assert.match(panel.shadowRoot.innerHTML,/name="season_mode"/);
  assert.match(panel.shadowRoot.innerHTML,/name="season_months"/);
  assert.match(panel.shadowRoot.innerHTML,/name="meal_type"/);
  assert.match(panel.shadowRoot.innerHTML,/name="breakfast_rule"/);
  assert.match(panel.shadowRoot.innerHTML,/Vorbereitung \/ Backen/);
  panel.submit({preventDefault(){},target:{dataset:{form:'recipe'},values:{name:'Tortellini-Suppe',categories:['dinner'],servings:'2',calories:'',ingredients:'',instructions:'',url:'',meal_type:'to_go',breakfast_rule:'weekday'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'recipe');
  assert.equal(requests.at(-1).data.details.meal_type,'to_go');
  assert.equal(requests.at(-1).data.details.breakfast_rule,'weekday');
  await click('close');
  await click('export-one',{rid:'1'});
  assert.equal(panel._editor.ids.size,1);
  assert.match(panel.shadowRoot.innerHTML,/Tortellini-Suppe/);
  await panel.exportRecipes([1],false);
  assert.equal(download,'rezept-Tortellini-Suppe.json');
  assert.equal(JSON.parse(await downloadedBlob.text()).name,'Tortellini-Suppe');
  await click('export-recipes');
  assert.equal(panel._editor.ids.size,2);
  await panel.exportRecipes([1,2],true);
  const collection=JSON.parse(await downloadedBlob.text());
  assert.equal(collection.schemaVersion,1);
  assert.equal(collection.recipes.length,2);
  assert.equal(collection.recipes[1].archived,true);
  await click('import-recipe');
  uploadInput.files=[{size:100,text:async()=>JSON.stringify(collection)}];
  await uploadInput.onchange();
  assert.equal(panel._editor.type,'import-batch');
  assert.match(panel.shadowRoot.innerHTML,/Vorhandene Rezepte werden standardmäßig übersprungen/);
  panel.submit({preventDefault(){},target:{dataset:{form:'import-batch'},values:{replace:false}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'import_recipes');
  assert.equal(requests.at(-1).data.replace,false);
  const big=Array.from({length:173},(_,i)=>({name:'Demo '+i+' 😀',categories:['dinner'],ingredients:[],photo:'data:image/jpeg;base64,'+'A'.repeat(32000)}));
  const beforeBig=requests.length;
  assert.equal(await panel.importBatch(big,false),true);
  const batch=requests.slice(beforeBig),begun=batch[0],parts=batch.filter(r=>r.action==='import_chunk');
  assert.equal(begun.action,'import_begin');
  assert.equal(batch.at(-1).action,'import_commit');
  assert.ok(begun.data.bytes>4*1024*1024);
  assert.ok(parts.every(r=>Buffer.byteLength(JSON.stringify(r),'utf8')<2*1024*1024));
  assert.equal(parts.map(r=>r.data.fragment).join(''),JSON.stringify({recipes:big,replace:false}));
  assert.equal(parts.reduce((n,r)=>n+Buffer.byteLength(r.data.fragment,'utf8'),0),begun.data.bytes);

  await click('import-recipe');
  uploadInput.files=[{size:100,text:async()=>JSON.stringify(collection.recipes[0])}];
  await uploadInput.onchange();
  assert.equal(panel._editor.type,'recipe');
  assert.equal(panel._editor.recipe.id,1);
  assert.match(panel.shadowRoot.innerHTML,/JSON-Vorschau/);
  await click('close');
  await click('tab',{key:'diagnostics'});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'diagnostics');
  assert.match(panel.shadowRoot.innerHTML,/SQLite-Diagnose/);
  assert.match(panel.shadowRoot.innerHTML,/Erreichbar/);
  assert.match(panel.shadowRoot.innerHTML,/4 KiB/);
  assert.match(panel.shadowRoot.innerHTML,/SQLite bereit/);
  await click('db-check');
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).data.check,true);
  assert.match(panel.shadowRoot.innerHTML,/OK ·/);
  await click('tab',{key:'week'});
  await new Promise(resolve=>setImmediate(resolve));
  await click('edit-meal',{day,slot:'breakfast'});
  assert.match(panel.shadowRoot.innerHTML,/Als Ereignis \/ Platzhalter/);
  assert.match(panel.shadowRoot.innerHTML,/name="recipe_ids"/);
  panel.submit({preventDefault(){},target:{dataset:{form:'meal'},values:{title:'Frühstück mit Brot',recipe_ids:['1','2'],note:'Kaffee',portions:'2'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).data.recipe_ids.length,2);
  assert.match(panel.shadowRoot.innerHTML,/Frühstück mit Brot/);
  assert.match(panel.shadowRoot.innerHTML,/data-act="detail-component"/);
  await click('edit-meal',{day,slot:'dinner'});
  panel.submit({preventDefault(){},target:{dataset:{form:'meal'},values:{title:'Raclette bei Freunden',is_event:true,event_type:'celebration',recipe_ids:['1'],note:'Silvester'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).data.kind,'event');
  assert.equal(requests.at(-1).data.recipe_ids.length,0);
  assert.match(panel.shadowRoot.innerHTML,/mealbox  event/);
  assert.match(panel.shadowRoot.innerHTML,/Raclette bei Freunden/);
  await click('day-note',{day});
  assert.match(panel.shadowRoot.innerHTML,/note_recipe_ids/);
  panel.submit({preventDefault(){},target:{dataset:{form:'note'},values:{note:'Brot backen',note_recipe_ids:['1'],shopping_1:true,prep_portions_1:'4',reminder_enabled:true,reminder_days:'1',reminder_time:'18:00',reminder_recipients:['a']}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).data.recipes[0].shopping,true);
  assert.equal(requests.at(-1).data.recipes[0].portions,4);
  assert.equal(requests.at(-1).data.reminder.time,'18:00');
  assert.equal(requests.at(-1).data.reminder.recipients[0],'a');
  assert.match(panel.shadowRoot.innerHTML,/data-act="detail-note"/);
  await click('detail-note',{day,rid:'1'});
  assert.equal(panel._editor.portions,4);
  assert.equal(panel._editor.noteDay,day);
  await click('close');
  await click('tab',{key:'attendance'});
  assert.match(panel.shadowRoot.innerHTML,/Dienstplan importieren/);
  assert.match(panel.shadowRoot.innerHTML,/Ganztägige Anwesenheit für einen Zeitraum/);
  assert.ok(!panel.shadowRoot.innerHTML.includes('class="week-table"'));
  await click('attendance-file');
  uploadInput.files=[{size:100,text:async()=>JSON.stringify({schemaVersion:1,type:'attendance',person:'b',days:[{date:'2027-01-04',breakfast:false,lunch:false,dinner:true,shift:'Frühdienst'}]})}];
  await uploadInput.onchange();
  assert.equal(panel.attendancePreview.person,'b');
  assert.match(panel.shadowRoot.innerHTML,/Frühdienst/);
  panel.submit({preventDefault(){},target:{dataset:{form:'attendance-apply'},values:{person:'b'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'attendance_import');
  assert.equal(requests.at(-1).data.person,'b');
  assert.equal(requests.at(-1).data.days[0].breakfast,false);
  assert.equal(panel.attendancePreview,null);
  panel.submit({preventDefault(){},target:{dataset:{form:'attendance-range'},values:{person:'a',from:'2027-01-04',to:'2027-01-06',home:'no'}}});
  assert.equal(panel.attendancePreview.days.length,3);
  assert.equal(panel.attendancePreview.days[2].dinner,false);
  assert.throws(()=>panel.validateAttendance({schemaVersion:1,type:'attendance',days:[{date:'2027-02-30',breakfast:true}]}));
  assert.throws(()=>panel.validateAttendance({schemaVersion:1,type:'attendance',days:[{date:'2027-01-04',breakfast:'ja'}]}));
  await click('close');
  await click('settings');
  await click('person-add');
  panel.input({target:{dataset:{personIndex:'2',field:'name'},value:'Test C'}});
  panel.submit({preventDefault(){},target:{dataset:{form:'settings'},values:{}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(panel.people().length,3);
  await click('tab',{key:'week'});
  assert.equal((panel.shadowRoot.innerHTML.match(/data-act="attendance"/g)||[]).length,9);
  await click('settings');
  panel.change({target:{dataset:{personIndex:'1',field:'active'},checked:false}});
  panel.change({target:{dataset:{personIndex:'2',field:'active'},checked:false}});
  panel.submit({preventDefault(){},target:{dataset:{form:'settings'},values:{}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(panel.people().length,1);
  assert.equal((panel.shadowRoot.innerHTML.match(/data-act="attendance"/g)||[]).length,3);
  fakeData.shopping_categories=['Obst & Gemüse','Grundnahrungsmittel'];
  fakeData.shopping_grouped=[
    {key:'salz',name:'Salz',category:'Grundnahrungsmittel',stock:true,status:'available',quantities:[{amount:5,unit:'g'}],unknown_count:0},
    {key:'tomaten',name:'Tomaten',category:'Obst & Gemüse',stock:false,status:'buy',quantities:[{amount:1.5,unit:'kg'}],unknown_count:0}
  ];
  await click('tab',{key:'shopping'});
  assert.match(panel.shadowRoot.innerHTML,/Muss gekauft werden/);
  assert.match(panel.shadowRoot.innerHTML,/Vorhanden zu Hause/);
  assert.match(panel.shadowRoot.innerHTML,/1,5 kg/);
  await click('shop-state',{key:'tomaten',state:'done'});
  assert.equal(fakeData.shopping_grouped[1].status,'done');
  await click('shop-edit',{key:'salz'});
  assert.match(panel.shadowRoot.innerHTML,/Dauerhafter Grundvorrat/);
  panel.submit({preventDefault(){},target:{dataset:{form:'shop-product'},values:{category:'Grundnahrungsmittel',stock:true}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'shopping_product');
  await click('tab',{key:'recipes'});
  await click('url-import');
  assert.match(panel.shadowRoot.innerHTML,/Rezept-URL/);
  panel.submit({preventDefault(){},target:{dataset:{form:'url-import'},values:{url:'https://example.com/recipe'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(panel._editor.recipe.name,'URL-Test');
  assert.match(panel.shadowRoot.innerHTML,/name="cook_minutes"/);
  await click('close');
  fakeData.recipes[0].details={prep_minutes:10,cook_minutes:30,tags:['schnell'],tools:['Backofen'],cookbooks:['Alltag']};
  fakeData.recipes[0].instructions='Teig mischen.\nBacken.';
  fakeData.recipes[0].ingredients=[{name:'Mehl',amount:200,unit:'g'}];
  await click('detail',{rid:'1'});
  assert.match(panel.shadowRoot.innerHTML,/Kochmodus/);
  await click('cook',{rid:'1'});
  assert.match(panel.shadowRoot.innerHTML,/Schritt 1 von 2/);
  await click('cook-next');
  assert.match(panel.shadowRoot.innerHTML,/Schritt 2 von 2/);
  panel.submit({preventDefault(){},target:{dataset:{form:'timer'},values:{name:'Backofen',minutes:'12',recipients:['a']}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'kitchen_timer');
  assert.match(panel.shadowRoot.innerHTML,/Backofen/);
  await click('close');
  await click('tab',{key:'today-view'});
  assert.match(panel.shadowRoot.innerHTML,/Vorbereitung & Notiz/);
  await click('tab',{key:'week'});
  await click('edit-meal',{day,slot:'lunch'});
  assert.match(panel.shadowRoot.innerHTML,/Wer benötigt eine Portion/);
  assert.match(panel.shadowRoot.innerHTML,/leftover_source/);
  panel.submit({preventDefault(){},target:{dataset:{form:'meal'},values:{recipe_ids:['1'],title:'Meal Prep',eats_a:'yes',cook_portions:'4',portions:'2'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).data.participation.a,true);
  assert.equal(requests.at(-1).data.cook_portions,4);
  await click('templates');
  panel.submit({preventDefault(){},target:{dataset:{form:'template-save'},values:{name:'Arbeitswoche'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(panel.shadowRoot.innerHTML,/Arbeitswoche/);
  await click('close');
  await click('tab',{key:'shopping'});
  await click('manual-add');
  panel.submit({preventDefault(){},target:{dataset:{form:'manual-add'},values:{name:'Kaffee',quantity:'500',unit:'g'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests.at(-1).action,'shopping_manual');
  await click('tab',{key:'pantry'});
  await click('pantry-add');
  panel.submit({preventDefault(){},target:{dataset:{form:'pantry-edit'},values:{name:'Mehl',quantity:'2',minimum:'1',unit:'kg',status:'enough'}}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(panel.shadowRoot.innerHTML,/Mindestreserve/);
  await click('tab',{key:'recipes'});
  await click('archive',{rid:'1'});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(fakeData.recipes[0].archived,true);
  await click('delete-recipe',{rid:'1'});
  assert.equal(requests.at(-1).action,'delete_recipe');
  assert.equal(fakeData.recipes.length,1);
  panel.disconnectedCallback();
  console.log('Full-page panel, sidebar toggle and shared settings contract passed.');
})().catch(err=>{console.error(err);process.exitCode=1;});

// Cumulative 1.2 UI contracts (browser clicks exercised in generate_preview.py).
for(const needle of ['Ernährungsübersicht','Vorbereitete Portionen','Zeitbudget, Bewertungen und Entscheidungslogik','name="prepared_id"','name="auto_batch"','name="reuse_fresh"','Version 1.2.4'])assert.ok(source.includes(needle),needle);

// 1.2.3: Independent and persistent recipe-bank filter, exact stock selection,
// no automatic write on a tap/drop, and only free actual stock for the week.
{
  const panel=new Panel();
  const today=new Date(),dateString=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
  const dateOffset=n=>{const d=new Date(today);d.setDate(d.getDate()+n);return dateString(d);};
  panel.week=dateOffset(0);
  panel.data={...structuredClone(fakeData),days:[],recipes:[
    {...fakeData.recipes[0],id:11,name:'Bewertete Pizza',ratings:{a:1},archived:false,categories:['dinner']},
    {...fakeData.recipes[0],id:12,name:'Unbewertetes Müsli',ratings:{},archived:false,categories:['breakfast']},
    {...fakeData.recipes[0],id:13,name:'Bewertetes Brot',ratings:{b:5},archived:false,effective_meal_type:'prep'},
    {...fakeData.recipes[0],id:14,name:'Archiviert',ratings:{a:5},archived:true},
  ],prepared_batches:[
    {id:'pizza',recipe_id:11,available:2,quantity:3,ready_on:dateOffset(-1),best_before:dateOffset(2),location:'fridge',planned:false},
    {id:'planned',recipe_id:11,available:2,quantity:2,ready_on:dateOffset(0),location:'fridge',planned:true},
    {id:'reserved',recipe_id:11,available:0,quantity:2,ready_on:dateOffset(0),location:'fridge'},
    {id:'expired',recipe_id:11,available:2,quantity:2,ready_on:dateOffset(-7),best_before:dateOffset(-1),location:'fridge'},
    {id:'later',recipe_id:11,available:2,quantity:2,ready_on:dateOffset(9),location:'freezer'},
    {id:'prep',recipe_id:13,available:2,quantity:2,ready_on:dateOffset(-1),location:'pantry'}
  ],food_leftovers:[
    {id:'rice',name:'Reis',available:250,quantity:250,unit:'g',state:'prepared',ready_on:dateOffset(-1),best_before:dateOffset(2),location:'fridge'}
  ]};
  const bank=()=>panel.renderWeek().split('class="pantry plan-recipe-bank"')[1];
  assert.match(bank(),/Bewertete Pizza/);
  assert.match(bank(),/Unbewertetes Müsli/);
  assert.doesNotMatch(bank(),/Archiviert/);
  panel.recipePool='all';panel.favoriteFilter='unrated';
  panel.change({target:{id:'bank-favorites',value:'rated',dataset:{}}});
  assert.match(bank(),/Bewertete Pizza/);
  assert.match(bank(),/Bewertetes Brot/);
  assert.doesNotMatch(bank(),/Unbewertetes Müsli/);
  assert.equal(panel.favoriteFilter,'unrated');assert.equal(panel.recipePool,'all');
  assert.equal(new Panel().bankFilter,'rated');
  panel.change({target:{id:'bank-favorites',value:'unrated',dataset:{}}});
  assert.match(bank(),/Unbewertetes Müsli/);assert.doesNotMatch(bank(),/Bewertete Pizza/);
  assert.deepEqual(Array.from(panel.stockBankEntries(),e=>e.lot.id).sort(),['pizza','rice']);
  assert.match(panel.renderStockBank(),/2 Portionen frei · 1 reserviert/);
  assert.match(panel.renderStockBank(),/250 g frei/);
  panel.api=()=>{throw Error('No write before explicit confirmation');};
  panel.openStockPlan('portion','pizza');
  assert.equal(panel._editor.kind,'portion');assert.equal(panel._editor.targetDay,dateOffset(0));
  panel.close();
  panel.openStockPlan('ingredient','rice',dateOffset(1),'lunch');
  assert.equal(panel._editor.targetDay,dateOffset(1));assert.equal(panel._editor.targetSlot,'lunch');
  panel.close();
  const dataTransfer={value:'',setData(type,value){this.value=value;},getData(){return this.value;}};
  panel.dragStart({target:{closest:selector=>selector.includes('data-stock-id')?{dataset:{stockKind:'portion',stockId:'pizza'}}:null},dataTransfer});
  assert.equal(dataTransfer.effectAllowed,'copy');
  panel.drop({target:{closest:()=>({dataset:{day:dateOffset(2),slot:'dinner'},classList:{remove(){},contains(){return false;}}})},preventDefault(){},dataTransfer});
  assert.equal(panel._editor.kind,'portion');assert.equal(panel._editor.targetDay,dateOffset(2));assert.equal(panel._editor.targetSlot,'dinner');
  panel.close();
  panel.openStockPlan('portion','pizza',dateOffset(3),'dinner');
  assert.equal(panel._editor,null);assert.match(panel.message,/Lagerzeitraum/);
  panel.change({target:{id:'bank-favorites',value:'all',dataset:{}}});
}

// 1.2.4: UI requires preview, forwards the week and exact token, supports
// optional inclusion, and never writes when confirmation is absent.
{
  const panel=new Panel();
  panel.week='2027-01-04';
  panel.data={...structuredClone(fakeData),days:[]};
  const calls=[];
  panel.api=async (action,data,week=panel.week)=>{
    calls.push({action,data,week});
    if(data.operation==='preview')return {week,remove:[{day:week,slot:'dinner',name:'Pizza'}],retained:[],token:'test-token'};
    return {...panel.data,notice:'1 Mahlzeit geleert.'};
  };
  (async()=>{
    await panel.click({target:{closest:()=>({dataset:{act:'clear-week'}})}});
    assert.equal(panel._editor.type,'clear-week');
    assert.match(panel.shadowRoot.innerHTML,/Vorschau prüfen/);
    assert.equal(calls.length,0);
    const form=values=>({has:key=>Boolean(values[key])});
    const editor=panel._editor;
    await panel.previewClearWeek(editor,form({include_locked:true}));
    assert.equal(calls[0].data.operation,'preview');
    assert.equal(calls[0].week,'2027-01-04');
    assert.match(panel.shadowRoot.innerHTML,/1 zu löschende Einträge/);
    panel.confirmClearWeek(editor,form({}));
    assert.equal(calls.length,1);
    panel.change({target:{name:'include_events',checked:true,dataset:{}}});
    assert.equal(editor.preview,null);
    await panel.previewClearWeek(editor,form({include_locked:true,include_events:true}));
    panel.confirmClearWeek(editor,form({confirmed:true}));
    await new Promise(resolve=>setImmediate(resolve));
    assert.deepEqual(JSON.parse(JSON.stringify(calls.at(-1).data)),{operation:'execute',token:'test-token',confirmed:true,include_locked:true,include_events:true});
  })().catch(err=>{console.error(err);process.exitCode=1;});
}
