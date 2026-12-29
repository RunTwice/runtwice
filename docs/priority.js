// Each independent batch reports its verdict at the end. A is first today.
const calculator = document.querySelector('#calculator');
const fields = [...calculator.querySelectorAll('input')];
const outputs = calculator.querySelectorAll('output');
const cn = document.documentElement.lang === 'zh-CN';
const number = new Intl.NumberFormat(document.documentElement.lang, {maximumFractionDigits: 2});

function updateCosts() {
  const valid = fields.every(field => field.validity.valid && Number.isFinite(field.valueAsNumber));
  calculator.querySelector('[role="alert"]').hidden = valid;
  const [a, b, planning] = fields.map(field => Math.round(field.valueAsNumber * 100));
  // Change in wall time for B-only failure, A-only failure and a complete pass.
  const changes = [planning - a, planning + b, planning];
  outputs.forEach((output, i) => {
    const change = changes[i];
    if (!valid) {
      output.textContent = '—';
    } else if (change === 0) {
      output.textContent = cn ? '不变' : 'No change';
    } else {
      const seconds = number.format(Math.abs(change) / 100);
      output.textContent = cn
        ? (change < 0 ? '提前 ' : '推迟 ') + seconds + ' 秒'
        : seconds + (change < 0 ? ' s earlier' : ' s later');
    }
    output.classList.toggle('earlier', valid && change < 0);
  });
}
calculator.addEventListener('input', updateCosts);
updateCosts();
