const get = id => document.getElementById(id)
const form = get('claim')
const validHash = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value)
const normalize = name => name.toLowerCase().replace(/[-_.]+/g, '-')
const messages = {
  MATCH: 'The active file has the expected digest.',
  MISMATCH: 'The published digest differs from the claim.',
  MISSING: 'The release lists other files but this filename is absent.',
  YANKED: 'PyPI marks this file as withdrawn.'
}
let result, sequence = 0
function show(status, detail, receipt) {
  result = receipt
  get('status').textContent = status
  get('status').style.color = status in messages && status !== 'MATCH' ? '#ffd299' : ''
  get('detail').textContent = detail
  get('digest').textContent = receipt?.observed || '—'
  get('source').textContent = receipt?.source || '—'
  if (receipt) get('source').href = receipt.source
  else get('source').removeAttribute('href')
  get('download').disabled = !receipt
}
function reset() {
  sequence++
  show('Ready', 'Submit the current claim to refresh the receipt.')
}
form.oninput = form.onreset = reset
get('negative').onclick = () => {
  form.reset()
  get('sha').value = '0'.repeat(64)
  form.requestSubmit()
}
form.onsubmit = async event => {
  event.preventDefault()
  const run = ++sequence
  const [name, version, filename, expected] = ['pkg','ver','file','sha'].map(id => get(id).value.trim())
  if (!/^[a-z0-9](?:[a-z0-9._-]{0,98}[a-z0-9])?$/i.test(name) ||
      !/^[0-9][a-z0-9._-]{0,79}$/i.test(version) ||
      !/^[a-zA-Z0-9][a-zA-Z0-9._+-]{0,239}\.(whl|tar\.gz|zip)$/.test(filename) ||
      !validHash(expected)) return show('Invalid claim', 'Check the package, exact version, filename and 64 lowercase hex characters.')
  const source = 'https://pypi.org/pypi/' + normalize(name) + '/' + version + '/json'
  show('Checking…', 'Reading release metadata from PyPI.')
  try {
    const response = await fetch(source, {signal: AbortSignal.timeout(15000), cache:'no-store'})
    if (!response.ok) throw Error()
    const body = await response.text()
    if (body.length > 2000000) throw Error()
    const {info, urls} = JSON.parse(body)
    if (normalize(info.name) !== normalize(name) || info.version !== version || !Array.isArray(urls) || !urls.length) throw Error()
    const files = urls.filter(f => {
      if (typeof f.filename !== 'string') throw Error()
      return f.filename === filename
    })
    if (files.length > 1) throw Error()
    const receipt = {source, filename, expected, verdict:'MISSING'}
    if (files.length) {
      const {digests, yanked} = files[0]
      if (!validHash(digests.sha256) || typeof yanked !== 'boolean') throw Error()
      receipt.observed = digests.sha256
      receipt.yanked = yanked
      receipt.verdict = yanked ? 'YANKED' : expected === receipt.observed ? 'MATCH' : 'MISMATCH'
    }
    if (run === sequence) show(receipt.verdict, messages[receipt.verdict], receipt)
  } catch {
    if (run === sequence) show('Unavailable', 'Check the exact release and network connection. No receipt was issued.')
  }
}
get('download').onclick = () => {
  if (!result) return
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([JSON.stringify(result, Object.keys(result).sort(), 2)], {type:'application/json'}))
  a.download = 'pypi-witness.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}

