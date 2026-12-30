const demo=true;let store={};try{localStorage.setItem('tbCheck','1');localStorage.removeItem('tbCheck');store=localStorage}catch{}
const $=s=>document.querySelector(s),root=$('#root'),pop=$('#popup'),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const paths=['M4 12l5 5L20 6','M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z','M9 6h12M9 12h12M9 18h12M2 6l1 1 3-3M2 12l1 1 3-3M2 18l1 1 3-3','M4 17h16l-2-3V9a6 6 0 0 0-12 0v5zM10 20q2 3 4 0','M3 5h18v16H3zM7 3v4M17 3v4M3 10h18','M4 20V9M11 20V3M18 20v-7','M12 5v14M5 12h14','M4 4l16 16M4 20L20 4','M15 6l-6 6 6 6','M9 6l6 6-6 6','M19 12a7 7 0 1 1-14 0 7 7 0 1 1 14 0M12 8v4l3 2','M3 6h18M3 12h18M3 18h18','M16 16l5 5M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0','M4 20l1-5L17 3l4 4L9 19zM14 6l4 4','M4 9a8 8 0 1 1 0 6M4 3v6h6','M4 6h16v13H4zM4 6l8 7 8-7','M10 4H4v16h6M9 12h12l-5-5m5 5-5 5']
const icon=i=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[i]+'"/></svg>'
const brand='<div class="brand"><i>'+icon(0)+'</i>TaskBuddy</div>',btn=(label,fn,i,cl='',title='')=>`<button type="button" class="${cl}" onclick="${fn}" ${title?'aria-label="'+title+'" title="'+title+'"':''}>${i==null?'':icon(i)}${label}</button>`,mini=(i,fn,t)=>btn('',fn,i,'mini',t)
const pad=n=>String(n).padStart(2,'0'),date=d=>[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('-'),at=s=>new Date(s+'T12:00'),shift=(s,n)=>{let d=at(s);d.setDate(d.getDate()+n);return date(d)},fmt=(s,o={month:'short',day:'numeric'})=>at(s).toLocaleDateString('en-US',o),time=s=>s?((+s.slice(0,2)%12)||12)+s.slice(2)+(s<'12'?' AM':' PM'):'',now=()=>date(new Date()),id=()=>crypto.randomUUID().replaceAll('-','')
const pages=['Pinboard','My tasks','Reminders','Calendar','Insights'],states=['Pending','In progress','Completed'],prices=['High','Medium','Low'],done=t=>t.status===states[2]
let data=[],version=0,user='',page=0,day=now(),filter='All',query='',timer=1500,until=0,msgTimer,editing,busy=false
function notify(s){clearTimeout(msgTimer);$('#toast').textContent=s;msgTimer=setTimeout(()=>$('#toast').textContent='',4400)}
function samples(){return ['Finish cloud architecture diagram','Review Python notes','Prepare project presentation','Submit weekly report','Study group check-in','Practice Linux commands','Plan tomorrow’s lab','Update project README','Check assignment deadline'].map((title,i)=>({title,id:id(),desc:'',date:shift(now(),[0,0,0,0,1,2,1,-1,1][i]),time:['23:59','19:00','21:30','10:30','11:00','12:00','','13:00','15:00'][i],priority:prices[[0,1,0,2,1,2,2,1,1][i]],status:states[[1,0,0,2,0,0,0,2,0][i]],kind:i===6||i===8?'plan':'task',alerts:[]}))}
function welcome(){root.innerHTML=`<div class="landing"><header>${brand}${btn('Create account',"auth('register')",null,'primary')}</header><section class="welcome"><div><div class="cap">Interactive prototype · Sample data</div><h1>Make room for what matters.</h1><p>Map out your week, break down deadlines and get a reminder before the next big thing.</p>${btn('Explore dashboard','launch()',9,'primary')} ${btn('Try sign-in',"auth('login')")}</div><div class="art"></div></section><div class="features"><div><b>01　Organize</b><p>Set priorities and track deadlines.</p></div><div><b>02　Plan ahead</b><p>Build tomorrow’s list and set reminders.</p></div><div><b>03　Stay focused</b><p>Try a focus session and review progress.</p></div></div></div>`}
function auth(mode,step=1,email=''){
 let title={login:'Welcome back',register:'Create an account',reset:'Reset password'}[mode]
 root.innerHTML=`<div class="landing"><header>${brand}${btn('Back to home','welcome()')}</header><section class="welcome"><form class="panel login"><div class="cap">Step ${step} of 3</div><progress value="${step}" max=3></progress><h2>${step===3?'Check your inbox':title}</h2>${step===1?'<label>Email address<input required maxlength="160" type=email autocomplete=email></label>':'<p>'+esc(email)+'</p>'}${step===2?'<label>'+(mode==='reset'?'New password':'Password')+'<input required type=password minlength=10 maxlength=100 autocomplete="'+(mode==='login'?'current':'new')+'-password"></label><small>Use at least 10 characters.</small>':''}${step===3?'<label>6-digit email code<input required inputmode=numeric pattern="[0-9]{6}" maxlength=6 autocomplete=one-time-code></label><small>Valid for five minutes. Five attempts allowed.</small>':''}<div class=err role=alert></div><button class=primary>${['','Continue','Send email code','Verify and continue'][step]}</button>${btn(mode==='login'?'Create account':'Sign in',"auth('"+(mode==='login'?'register':'login')+"')",null,'link')}${btn('Forgot password?', "auth('reset')",null,'link')}${step===3?btn('Request a new code',"auth('"+mode+"')",null,'link'):''}</form><div class=art></div></section></div>`

 let box=$('input')
 if(step===1){box.value='akshay@example.com';box.readOnly=true}
 if(step===2){box.value='DemoPass2026';box.readOnly=true;$('.login small').textContent='Sample password filled in. No real credentials needed.';$('.login .primary').textContent='Show demo code'}
 if(step===3){$('h2').textContent='Verify your email';$('.login small').innerHTML='Simulated inbox · Your code is <b>482913</b>. No email was sent.';box.focus()}
 $('form').onsubmit=e=>{e.preventDefault();if(step<3)return auth(mode,step+1,'akshay@example.com');if(box.value!=='482913')return $('.err').textContent='Try the demo code 482913.';launch()}
}
function launch(){page=0;day=now();query='';filter='All';boot()}
function leave(){timer=1500;until=0;welcome()}
function tour(n=0){
 const steps=[[0,'Your day at a glance','Select a note to edit it. Click the circle beside a task to complete it. Try the 25-minute timer when you want to focus.'],[1,'Set a deadline','Choose New task, enter a title and add up to five reminders. To edit or delete a saved task, select its title.'],[2,'Plan tomorrow','Add a timed or untimed item. Move unfinished items to the next day with the button below the list.'],[3,'Explore the month','Click a date to see its agenda. New tasks use the selected date.'],[4,'See your progress','The chart counts completed items by day. Your edits stay in this browser. Reset preview restores the sample data.']]
 let [i,title,copy]=steps[n];go(i)
 pop.innerHTML='<div class=row><small>QUICK TOUR · '+(n+1)+' / 5</small>'+mini(7,'pop.close()','Close')+'</div><h2>'+title+'</h2><p style="margin:14px 0">'+copy+'</p><div class=row>'+(n?btn('Back','tour('+(n-1)+')',8):btn('Exit tour','pop.close()'))+btn(n===4?'Go to overview':'Next',n===4?'pop.close();go(0)':'tour('+(n+1)+')',9,'primary')+'</div>'
 if(!pop.open)pop.showModal()
}
function go(n){page=n;filter='All';query='';day=shift(now(),n===2?1:0);render();scrollTo(0,0)}
function render(){
 let name=user.split('@')[0].split(/[._0-9]/)[0]||'Friend';name=esc(name[0].toUpperCase()+name.slice(1,16))
 root.innerHTML=`<aside><div class=row>${brand}${btn('',"$('aside').classList.remove('open')",7,'mob','Close navigation')}</div><label>Workspace</label><nav>${pages.map((v,i)=>btn(v,'go('+i+')',i+1,i===page?'sel':'')).join('')}</nav><div class=grow></div>${btn('Quick tour','tour()',9)}${btn('Sign out','leave()',16)}${demo?btn('Reset preview','resetDemo()',14):btn('Sign out','logout()',16)}<div class=profile><span class=avatar>${name.slice(0,1)}</span><div class=grow><b>${name}</b><small class=ell>${demo?'Local preview':esc(user)}</small></div></div></aside><main><header>${btn('',"$('aside').classList.add('open')",11,'mob','Open navigation')}<h2 class=grow>${pages[page]}</h2><div class=actions><label class=search>${icon(12)}<input type=search placeholder="Search tasks…" aria-label="Search tasks" value="${esc(query)}" oninput="query=this.value;content()"></label>${btn(page===2?'Add item':'New task','edit()',6,'primary')}</div></header><div id=content></div></main>`
 content()
}
function resetDemo(){if(confirm('Replace your preview changes with sample tasks?')){data=samples();store.tbScrapbook=JSON.stringify(data);go(0)}}
async function logout(){await api('logout',{});location.reload()}
function pick(s){day=s;content()}
function arrows(step=1){return mini(8,'pick(shift(day,-'+step+'))','Previous')+mini(9,'pick(shift(day,'+step+'))','Next')}
function list(a){return [...a].sort((x,y)=>done(x)-done(y)||(x.date+x.time).localeCompare(y.date+y.time)).map(t=>`<div class="task ${done(t)?'done':''}">${btn(done(t)?icon(0):'',"toggle('"+t.id+"')",null,'check',done(t)?'Reopen':'Complete')}<button class="info grow" onclick="edit('${t.id}')"><b class=ell>${esc(t.title)}</b><small>${icon(t.alerts.length?3:10)} ${t.date===now()?'Today':fmt(t.date)} ${time(t.time)} · ${t.status}${t.alerts.length?' · '+t.alerts.length+' email':''}</small></button><span class="pill ${t.priority}">${t.kind==='plan'?'Plan':t.priority}</span>${mini(13,"edit('"+t.id+"')",'Edit')}</div>`).join('')||'<p class=empty>No items here yet.</p>'}
function strip(){let start=shift(day,-((at(day).getDay()+6)%7));return '<div class=week>'+Array.from({length:7},(_,i)=>{let s=shift(start,i);return btn('<small>'+fmt(s,{weekday:'short'})+'</small>'+Number(s.slice(-2))+'<i class="'+(data.some(t=>t.date===s)?'dot':'')+'"></i>',"pick('"+s+"')",null,s===day?'sel':'')}).join('')+'</div>'}
const percent=a=>a.length?Math.round(100*a.filter(done).length/a.length):0
function content(){
 let all=data.filter(t=>t.kind==='task'),a=data.filter(t=>t.date===day),pct=percent(all),next=all.filter(t=>!done(t)).sort((x,y)=>(x.date+x.time).localeCompare(y.date+y.time)),soon=next.find(t=>new Date(t.date+'T'+t.time)>new Date()),late=next.filter(t=>new Date(t.date+'T'+t.time)<new Date()),label=day===now()?'Today':fmt(day),panel=s=>'<section class=panel>'+s+'</section>',row=(a,b)=>'<div class=row><h2>'+a+'</h2><div>'+b+'</div></div>',tabs=['All',...states,'High','Overdue']
 let summary=panel('<h2>Task progress</h2><div class=ring style="background:conic-gradient(#19755f '+pct+'%,#e7efea 0)"><div><b>'+pct+'%</b><small>Completed</small></div></div><div class=stats>'+['Total','Open','Done'].map((s,i)=>'<div><b>'+[all.length,next.length,all.length-next.length][i]+'</b><small>'+s+'</small></div>').join('')+'</div>')
 let html=''
 if(query.trim())html=panel('<h2>Search results</h2>'+list(data.filter(t=>(t.title+' '+t.desc).toLowerCase().includes(query.trim().toLowerCase()))))
 else if(page===0)html=board(all,soon)
 else if(page===1)html=panel(row('All tasks','<small>'+all.length+' tasks</small>')+'<div class=tabs>'+tabs.map(s=>btn(s,"filter='"+s+"';content()",null,s===filter?'sel':'')).join('')+'</div>'+list(all.filter(t=>filter==='All'||filter===t.status||filter===t.priority||filter==='Overdue'&&late.includes(t))))
 else if(page===2){a=a.filter(t=>t.kind==='plan');html=panel(row('Daily plan · '+label,arrows())+strip()+'<p>'+a.filter(done).length+' of '+a.length+' complete · '+a.filter(t=>t.alerts.length).length+' of 10 emails</p><progress max=100 value='+percent(a)+'></progress>'+list(a)+btn('Move unfinished to '+fmt(shift(day,1)),'carry()',9,'link'))}
 else if(page===3){let first=day.slice(0,8)+'01',n=new Date(at(first).getFullYear(),at(first).getMonth()+1,0).getDate();html=panel(row(fmt(first,{month:'long',year:'numeric'}),mini(8,"pick(shift(day.slice(0,8)+'01',-1))",'Previous month')+btn('Today','pick(now())')+mini(9,"pick(shift(day.slice(0,8)+'01',"+n+"))",'Next month'))+'<div class=month>'+['Mo','Tu','We','Th','Fr','Sa','Su'].map(v=>'<small>'+v+'</small>').join('')+'<i></i>'.repeat((at(first).getDay()+6)%7)+Array.from({length:n},(_,i)=>{let s=shift(first,i),k=data.filter(t=>t.date===s).length;return btn(i+1+'<small>'+(k?'• '+k:'')+'</small>',"pick('"+s+"')",null,'day '+(s===day?'sel ':'')+(s===now()?'today':''))}).join('')+'</div><h3>'+label+'</h3>'+list(a))}
 else {let days=Array.from({length:7},(_,i)=>shift(now(),i-6)),counts=days.map(s=>data.filter(t=>done(t)&&t.finished===s).length);html='<div class=grid>'+panel('<h2>Completed in the last 7 days</h2><div class=bars>'+counts.map((v,i)=>'<div>'+v+'<i style="height:'+Math.max(3,120*v/Math.max(1,...counts))+'px"></i><small>'+fmt(days[i],{weekday:'short'})+'</small></div>').join('')+'</div><h3>Overdue tasks</h3>'+list(late))+summary+'</div>'}
$('#content').innerHTML=html;tick()
}
function focusRun(reset=false){if(reset){until=0;timer=1500}else if(until)until=0;else until=Date.now()+timer*1000;content()}
function tick(){if(until){timer=Math.max(0,Math.ceil((until-Date.now())/1000));if(!timer){until=0;timer=1500;notify('Focus session complete. Take a break!');content()}}
 if($('.timer'))$('.timer').textContent=pad(Math.floor(timer/60))+':'+pad(timer%60)
 let c=$('.count');if(c){let s=Math.ceil((new Date(c.dataset.until)-Date.now())/1000);c.textContent=s>0?Math.floor(s/3600)+'h '+pad(Math.floor(s/60)%60)+'m '+pad(s%60)+'s':'Due now'}}
setInterval(tick,1000)
let ordering='Pinned order'
function paper(t,i,preview=false){
 const when=t.date===now()?'Today':t.date===shift(now(),1)?'Tomorrow':t.date?fmt(t.date):'Select date'
 const late=!done(t)&&new Date(t.date+'T'+t.time)<new Date()
 return `<article class="paper tone${i%6} ${done(t)?'finished':''}"><div class=row><small class="${late?'late':''}">${icon(10)} ${when} · ${time(t.time)}${late?' · Late':''}</small>${preview?'':btn(done(t)?icon(0):'',"toggle('"+t.id+"')",null,'check',done(t)?'Reopen':'Complete')}</div><button type=button class=note ${preview?'disabled':"onclick=\"edit('"+t.id+"')\""}><b>${esc(t.title)||'Your task title'}</b><span>${esc(t.desc)}</span></button><div class=tags><strong class="${t.priority}">${t.priority}</strong><small>${t.status}</small>${t.alerts.length?'<small>'+icon(3)+' '+t.alerts.length+'</small>':''}</div><i class=stamp>${['☆','✈','☁','☼','☕︎','✳'][i%6]}</i></article>`
}
function board(a,soon){
 let shown=a.filter(t=>filter==='All'||filter===t.status||filter==='Today'&&t.date===now()||filter==='High priority'&&t.priority==='High')
 if(ordering==='Due date')shown.sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time))
 if(ordering==='Priority')shown.sort((a,b)=>prices.indexOf(a.priority)-prices.indexOf(b.priority))
 return `<div class="row intro"><section><div class=cap>${fmt(now(),{weekday:'long',month:'long',day:'numeric'})}</div><h1>My pinboard</h1><p>${a.filter(done).length} of ${a.length} tasks complete <progress max=100 value=${percent(a)}></progress></p></section><section class=clock><div class=row><span>${icon(10)} Focus &nbsp; <b class=timer></b></span>${btn(until?'Pause':'Start','focusRun()',null,'primary')}${mini(14,'focusRun(true)','Reset timer')}</div>${soon?'<small>Next deadline in <b class=count data-until="'+soon.date+'T'+soon.time+'"></b></small>':''}</section></div><div class="row sorts"><div class=tabs>${['All','Today','High priority','In progress','Completed'].map(x=>btn(x,"filter='"+x+"';content()",null,x===filter?'sel':'')).join('')}</div><select aria-label="Sort tasks" onchange="ordering=this.value;content()">${['Pinned order','Due date','Priority'].map(x=>'<option '+(ordering===x?'selected':'')+'>'+x+'</option>').join('')}</select></div><section class=notes>${shown.map(t=>paper(t,a.indexOf(t))).join('')||'<p>No matching notes yet.</p>'}${btn('Pin a task','edit()',6,'more')}</section>`
}
function paint(){
 let f=new FormData($('#editor')),a=data.filter(x=>x.kind==='task')
 $('#mock').innerHTML=paper({title:f.get('title'),desc:f.get('desc'),date:f.get('date'),time:f.get('time'),priority:f.get('Priority')||'Low',status:f.get('Status'),alerts:f.has('mail')?[1]:f.getAll('alert')},a.includes(editing)?a.indexOf(editing):a.length,true)
 if($('#alerts'))$('#num').textContent=$('#alerts').children.length+' / 5'
}
function quick(n){$('#editor').elements.date.value=shift(now(),n);paint()}
function preset(n){
 let f=$('#editor').elements,d=new Date(f.date.value+'T'+f.time.value)
 d.setMinutes(d.getMinutes()-n)
 if(isNaN(+d)||d<=new Date())return $('.err').textContent='Choose a later deadline for this reminder.'
 let v=date(d)+'T'+pad(d.getHours())+':'+pad(d.getMinutes())
 if(new FormData($('#editor')).getAll('alert').includes(v))return $('.err').textContent='This reminder is already set.'
 addAlert(v)
}
function addAlert(v=''){
 let box=$('#alerts');if(box.children.length>=5)return $('.err').textContent='Five reminders maximum.'
 $('.err').textContent=''
 box.insertAdjacentHTML('beforeend','<div class=actions><input aria-label="Reminder time" type=datetime-local required name=alert value="'+v+'">'+mini(7,'this.parentElement.remove();paint()','Remove reminder')+'</div>');paint()
}
function edit(key){
 editing=data.find(t=>t.id===key)||{id:id(),kind:page===2?'plan':'task',date:page===2||page===3?day:shift(now(),new Date().getHours()>=18?1:0),time:page===2?'':'18:00',priority:'Medium',status:'Pending',alerts:[]}
 let t=editing,plan=t.kind==='plan'
 pop.className='book'
 pop.innerHTML=`<form id=editor><div class=fields><div class=topline><h2>${key?'Edit':'New'} ${plan?'planner item':'task'}</h2>${mini(7,'pop.close()','Close')}</div><input autocomplete=off class=title4 name=title autofocus required maxlength=110 aria-label="Task title" value="${esc(t.title)}" placeholder="What needs doing?"><textarea aria-label="Notes" name=desc rows=2 maxlength=600 placeholder="Add a few notes…">${esc(t.desc)}</textarea>
 <div class=row><label>Due date<input name=date type=date required value="${t.date}"></label><label>Time${plan?' (optional)':''}<input name=time type=time ${plan?'':'required'} value="${t.time}"></label></div>
 <div class=shorts>${btn('Today','quick(0)')}${btn('Tomorrow','quick(1)')}</div>
 ${plan?'':'<label>Priority</label><div class=choices>'+prices.map(p=>'<label class="'+p+'"><input type=radio name=Priority value="'+p+'" '+(p===t.priority?'checked':'')+'>'+p+'</label>').join('')+'</div>'}
 <label>Status<select name=Status>${states.map(v=>'<option '+(v===t.status?'selected':'')+'>'+v+'</option>').join('')}</select></label>
 ${plan?'<label class=actions><input style="width:auto" type=checkbox name=mail '+(t.alerts.length?'checked':'')+'> Email me at this time</label>':'<div class=topline><label>Email reminders</label><small id=num></small></div><div class=shorts>'+btn('15 min before','preset(15)')+btn('1 hour before','preset(60)')+btn('Custom','addAlert()',6)+'</div><div id=alerts></div>'}
 <p class=err role=alert></p></div><section class=proof><div class=cap>On your board</div><div id=mock></div><small>Local time · ${demo?'Preview only. No emails sent.':'Confirm your SNS subscription for notifications.'}</small></section><footer class=actions>${key?btn('Delete','removeItem()',null,'danger'):''}<span class=grow></span>${btn('Cancel','pop.close()')}<button class=primary>${key?'Save changes':plan?'Add item':'Pin task'}</button></footer></form>`
 pop.onclose=()=>pop.className=''
 $('#editor').oninput=paint
 if(!plan)t.alerts.forEach(addAlert);paint();pop.showModal()
 $('#editor').onsubmit=e=>{e.preventDefault();let f=new FormData(e.target),text=f.get('title').trim(),d=f.get('date'),h=f.get('time'),alerts=plan?(f.has('mail')?[d+'T'+h]:[]):f.getAll('alert')
 if(!text)return $('.err').textContent='Enter a title.'
 if(alerts.length&&!h)return $('.err').textContent='Choose a time for your email.'
 if(new Set(alerts).size!==alerts.length||alerts.some(a=>a>d+'T'+h||(!t.alerts.includes(a)&&new Date(a)<=new Date())))return $('.err').textContent='Choose different future reminders at or before the deadline.'
 update({...t,title:text,desc:f.get('desc'),date:d,time:h,alerts,status:f.get('Status'),priority:f.get('Priority')||'Low'})}
}
function update(t){let old=data.find(a=>a.id===t.id);t.finished=done(t)?old?.finished||now():'';save(old?data.map(a=>a===old?t:a):[...data,t],t.date)}
function toggle(k){let t=data.find(a=>a.id===k);update({...t,status:done(t)?states[0]:states[2]})}
function removeItem(){if(confirm('Delete this item and its reminders?'))save(data.filter(t=>t.id!==editing.id))}
function carry(){let next=shift(day,1);if(!data.some(t=>t.kind==='plan'&&t.date===day&&!done(t)))return notify('No unfinished items.');if(confirm('Move unfinished items to '+next+' with the same times?'))save(data.map(t=>t.kind==='plan'&&t.date===day&&!done(t)?{...t,date:next,alerts:t.alerts.map(a=>next+a.slice(10))}:t),next)}
async function save(items,d){
 if(busy)return;busy=true
 try{for(let s of new Set(items.map(t=>t.date))){let a=items.filter(t=>t.kind==='plan'&&t.date===s);if(a.length>50||a.filter(t=>t.alerts.length).length>10)throw Error('Limit per day is 50 planner items and 10 emails.')}
 let msg='Saved'
 if(demo){store.tbScrapbook=JSON.stringify(items);msg='Saved in preview · No email sent'}
 else {let a=await api('save',{items,version,zone:Intl.DateTimeFormat().resolvedOptions().timeZone});version=a.version;msg=a.message||msg}
 data=items;if(pop.open&&d){filter="All";query="";$(".search input").value=""}if(d&&(pop.open||page===2))day=d;pop.close();content();notify(msg)
 }catch(x){if(pop.open)$('.err').textContent=x.message;else notify(x.message)}finally{busy=false}
}
async function boot(){try{
 if(demo){user='Akshay';data=JSON.parse(store.tbScrapbook||'null')||samples();for(let t of data)if(done(t)&&!t.finished)t.finished=t.date;store.tbScrapbook=JSON.stringify(data)}
 else{let a=await api('me');if(!a.email)return welcome();user=a.email;version=a.version;data=a.items;if(a.pending)notify('Confirm the AWS subscription email to receive task alerts.')}
 render()
}catch(x){root.textContent='Could not load workspace. '+x.message}}

launch()