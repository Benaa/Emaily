const slider = document.getElementById('threshold')
if (slider) {
  const format = new Intl.NumberFormat('cs-CZ', { minimumFractionDigits: 3 })
  const upper=document.getElementById('auto-threshold')
  const refresh = () => {
    const threshold = slider.valueAsNumber
    document.getElementById('auto-value').value=format.format(upper.valueAsNumber)
    document.querySelectorAll('input[name=auto_threshold]').forEach(field=>field.value=upper.value)
    document.getElementById('value').value = format.format(threshold)
    document.querySelectorAll('input[name=threshold]').forEach(field => {
      field.value = slider.value
    })
    document.querySelectorAll('[data-score]').forEach(example => {
      const review = Number(example.dataset.score) < threshold
      example.querySelector('strong').textContent = review ? 'Silnější AI' : Number(example.dataset.score)>=upper.valueAsNumber ? 'Pravidlo P01' : 'Standardní AI'
      example.classList.toggle('review', review)
    })
  }
  upper.addEventListener('input',()=>{if(slider.valueAsNumber>upper.valueAsNumber)slider.value=upper.value;refresh()})
  slider.addEventListener('input',()=>{if(slider.valueAsNumber>upper.valueAsNumber)upper.value=slider.value;refresh()})
  refresh()
  const explain = document.getElementById('explain')
  const settings = document.getElementById('embedding-settings')
  const stages = document.querySelectorAll('.stage, .source')
  stages.forEach(stage => stage.addEventListener('click', () => {
    const open = stage.getAttribute('aria-expanded') !== 'true'
    stages.forEach(s => s.setAttribute('aria-expanded', open && s === stage))
    document.querySelector('.rail').dataset.focus=open ? stage.dataset.source || '' : ''
    explain.hidden = !open
    settings.hidden = !open || !stage.getAttribute('aria-controls').split(' ').includes(settings.id)
    explain.textContent = open ? stage.dataset.info : ''
  }))
}


const rail = document.querySelector('.rail')
function drawRoutes(){
  const box=rail.getBoundingClientRect()
  if(!box.width)return
  const point=selector=>{
    const rect=rail.querySelector(selector+' .icon').getBoundingClientRect()
    return {x:rect.left-box.left+rect.width/2,y:rect.top-box.top+rect.height/2,r:rect.width/2+4}
  }
  const [a,b,t,c,p,u,l,e,f,g]=['.s1','.s2','.intake','.s3','.auto.stage','.standard.stage','.review.stage','.s5','.s6','.s7'].map(point)
  const small=c.y>b.y+40
  const paths=[]
  function arrow(d,x,y,angle,kind='edge'){
    const active=rail.dataset.route===kind
    paths.push('<g class="'+kind+'"><path d="'+d+'" stroke="currentColor" stroke-width="'+(active?2.8:1.7)+'" fill="none" stroke-linecap="round"/><path transform="translate('+x+' '+y+') rotate('+angle+')" d="M0 0L-8 -4.5V4.5Z" fill="currentColor"/></g>')
  }
  function link(p,q,kind){
    const dir=p.x<q.x?1:-1
    const x=p.x+p.r*dir, z=q.x-q.r*dir, mid=(x+z)/2
    arrow('M'+x+' '+p.y+' C'+mid+' '+p.y+' '+mid+' '+q.y+' '+(z-6*dir)+' '+q.y,z,q.y,dir>0?0:180,kind)
  }
  function down(p,q,sel){
    const bottom=rail.querySelector(sel+' .label').getBoundingClientRect().bottom-box.top+4
    const offset=Math.min(12,(q.y-q.r-bottom-7)/3)
    arrow('M'+p.x+' '+bottom+' q0 '+offset+' '+(-offset)+' '+offset+' H'+(q.x+offset)+' q'+(-offset)+' 0 '+(-offset)+' '+offset+' V'+(q.y-q.r-6),q.x,q.y-q.r,90)
  }
  link(a,b);link(b,t)
  if(small){down(t,c,'.intake');down(e,f,'.s5')}
  else{link(t,c);link(e,f)}
  link(c,p,'auto');link(p,e,'auto')
  link(c,u,'standard');link(c,l,'review')
  link(u,e,'standard');link(l,e,'review')
  link(f,g)
  const risk=point('.direct.stage')
  const dx=small?c.r*.72:0, dy=small?c.r*.72:c.r
  const x=c.x+dx,z=e.x-dx
  arrow('M'+x+' '+(c.y-dy)+' V'+(risk.y+12)+' q0 -12 12 -12 H'+(risk.x-risk.r-6),risk.x-risk.r,risk.y,0,'direct')
  arrow('M'+(risk.x+risk.r)+' '+risk.y+' H'+(z-12)+' q12 0 12 12 V'+(e.y-dy-6),z,e.y-dy,90,'direct')
  if(!small){
    const rect=sel=>rail.querySelector(sel).getBoundingClientRect()
    // Separate dashed inputs to both classifiers via the embedding stage.
    for(const node of [u,l]){
      const x=c.x+c.r, z=node.x-node.r, mid=(x+z)/2
      const offset=node===u?6:9
      arrow('M'+x+' '+(c.y+offset)+' C'+mid+' '+(c.y+offset)+' '+mid+' '+(node.y+offset)+' '+(z-6)+' '+(node.y+offset),z,node.y+offset,0,'feed feed-rules')
    }
    const source=rect('.src-rules')
    const left=source.left-box.left+source.width/2
    const base=source.bottom-box.top
    const end=c.x-c.r*.72
    const y=c.y-c.r*.72
    arrow('M'+left+' '+base+' C'+left+' '+(base+28)+' '+end+' '+(base+16)+' '+end+' '+(y-6),end,y,90,'feed feed-rules')
    arrow('M'+f.x+' '+(rect('.src-docs').bottom-box.top)+' V'+(f.y-f.r-6),f.x,f.y-f.r,90,'feed feed-docs')
    const api=rect('.src-api')
    const connect=(node,sel)=>{
      const bottom=rect(sel+' .label').bottom-box.top+6
      const start=api.right-box.left
      const bus=api.top-box.top+api.height/2
      const d=node===t?'M'+t.x+' '+(api.top-box.top):'M'+start+' '+bus+' H'+(node.x-12)+' q12 0 12 -12'
      arrow(d+' V'+(bottom+6),node.x,bottom,-90,'feed feed-api')
    }
    connect(t,'.intake');connect(e,'.s5');connect(f,'.s6')
  }
  rail.querySelector('.links').innerHTML=paths.join('')
}
if(rail){
  new ResizeObserver(drawRoutes).observe(rail)
  window.addEventListener('resize',drawRoutes)
  document.fonts.ready.then(drawRoutes)
  drawRoutes()
}
