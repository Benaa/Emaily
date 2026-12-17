(() => {
  const root = document.documentElement
  const url = new URL(location.href)
  const key = 'emaily-view'
  let chosen = url.searchParams.get('v')
  try { chosen ||= localStorage.getItem(key) } catch {}
  root.dataset.view = /^[1-5]$/.test(chosen) ? chosen : '1'

  document.addEventListener('DOMContentLoaded', () => {
    const buttons = document.querySelectorAll('[data-choice]')
    if (!buttons.length) return
    const select = value => {
      root.dataset.view = value
      buttons.forEach(b => b.setAttribute('aria-pressed', b.dataset.choice === value))
      try { localStorage.setItem(key, value) } catch {}
    }
    select(root.dataset.view)
    buttons.forEach(b => b.addEventListener('click', () => {
      select(b.dataset.choice)
      url.searchParams.set('v', b.dataset.choice)
      history.replaceState(null, '', url)
    }))
    const explain = document.getElementById('explain')
    const stages = document.querySelectorAll('.stage')
    stages.forEach(stage => stage.addEventListener('click', () => {
      const open = stage.getAttribute('aria-expanded') !== 'true'
      stages.forEach(s => s.setAttribute('aria-expanded', open && s === stage))
      explain.hidden = !open
      explain.textContent = open ? stage.dataset.info : ''
    }))
  })
})()
