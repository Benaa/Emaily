const slider = document.getElementById('threshold')
if (slider) {
  const format = new Intl.NumberFormat('cs-CZ', { minimumFractionDigits: 3 })
  const refresh = () => {
    const threshold = slider.valueAsNumber
    document.getElementById('value').value = format.format(threshold)
    document.querySelectorAll('input[name=threshold]').forEach(field => {
      field.value = slider.value
    })
    document.querySelectorAll('[data-score]').forEach(example => {
      const review = Number(example.dataset.score) < threshold
      example.querySelector('strong').textContent = review ? 'Silnější AI' : 'Standardní AI'
      example.classList.toggle('review', review)
    })
  }
  slider.addEventListener('input', refresh)
  refresh()
  const explain = document.getElementById('explain')
  const settings = document.getElementById('embedding-settings')
  const stages = document.querySelectorAll('.stage')
  stages.forEach(stage => stage.addEventListener('click', () => {
    const open = stage.getAttribute('aria-expanded') !== 'true'
    stages.forEach(s => s.setAttribute('aria-expanded', open && s === stage))
    explain.hidden = !open
    settings.hidden = !open || !stage.getAttribute('aria-controls').split(' ').includes(settings.id)
    explain.textContent = open ? stage.dataset.info : ''
  }))
}
