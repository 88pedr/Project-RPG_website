const style=document.createElement('link')
style.rel='stylesheet'
style.href=new URL('./navegacao.css',import.meta.url)
document.head.append(style)

export function navigation(bar,title){
  bar.classList.add('guild-nav')
  const link=document.createElement('a')
  const sheet=location.pathname.startsWith('/app/grimorio/')
  const fromSheet=!sheet && document.referrer.startsWith(location.origin+'/app/grimorio/') && window.opener && !window.opener.closed &&
    window.opener.location.pathname.startsWith('/app/grimorio/')
  link.href=fromSheet?'/app/grimorio/pages/index.html':'/src/APP/?mesa'
  link.textContent=fromSheet?'Voltar à ficha':'Voltar ao painel'
  if(fromSheet)link.onclick=e=>{
    if(window.opener&&!window.opener.closed){
      e.preventDefault()
      window.opener.focus()
      window.close()
    }
  }
  const heading=document.createElement('strong')
  heading.textContent=title
  bar.prepend(link,heading)
  if(!sheet)return
  const $=id=>document.getElementById(id)
  const modes=document.createElement('div')
  modes.className='modes'
  const mesa=document.createElement('button')
  mesa.textContent='Mesa'
  mesa.disabled=true
  modes.append(mesa,$('edit'),$('preview'))
  const more=document.createElement('button')
  more.textContent='•••'
  more.setAttribute('aria-label','Arquivos e opções')
  const menu=document.createElement('div')
  menu.id='guild-files'
  menu.popover='auto'
  more.popoverTargetElement=menu
  for(const id of ['reload','read','write','portable'])menu.append($(id))
  menu.onclick=()=>menu.hidePopover()
  const theme=$('theme')
  theme.title=theme.textContent
  theme.setAttribute('aria-label',theme.title)
  theme.textContent='◐'
  bar.append(modes,$('status'),$('undo'),$('cancel'),$('save'),theme,more,menu)
  return (editing,preview)=>{
    mesa.hidden=editing&&!preview
    mesa.disabled=true
    $('preview').textContent=preview?'Forja':'Mesa'
    $('preview').style.order=preview?1:-1
    if(editing&&!preview){
      $('edit').hidden=false
      $('edit').disabled=true
    }else $('edit').disabled=false
    $('status').hidden=['Mesa','Forja'].includes($('status').textContent)
  }
}
