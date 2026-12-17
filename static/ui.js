document.querySelectorAll('[data-open]').forEach(button => {
  button.onclick = () => document.getElementById(button.dataset.open).showModal()
})
document.querySelectorAll('[data-close]').forEach(button => {
  button.onclick = () => button.closest('dialog').close()
})
document.querySelector('[data-dismiss]')?.addEventListener('click', e => e.target.parentNode.remove())
document.querySelector('[name=rule]')?.addEventListener('change', e => {
  document.querySelector('[name=priority]').value = e.target.selectedOptions[0].dataset.priority
})
document.querySelectorAll('form').forEach(form => form.addEventListener('submit', () => {
  document.body.classList.add('loading')
}))
window.addEventListener('pageshow', () => document.body.classList.remove('loading'))
