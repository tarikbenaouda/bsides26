const sealedFlag = [
  0x47, 0x5a, 0x55, 0x58, 0x5e, 0x5d, 0x55, 0x46,
  0x55, 0x47, 0x49, 0x47, 0x07, 0x5e, 0x53, 0x04,
  0x5f, 0x03, 0x6b, 0x46, 0x00, 0x6b, 0x46, 0x58,
  0x07, 0x6d, 0x53, 0x46, 0x01, 0x47, 0x6b, 0x40,
  0x00, 0x04, 0x59, 0x01, 0x07, 0x4f
];

function decodeFlag(code) {
  const bytes = sealedFlag.map((byte, i) => byte ^ code.charCodeAt(i % code.length));
  return String.fromCharCode(...bytes);
}

const lock = document.querySelector('.lock');
const door = document.querySelector('.door');
const inside = document.querySelector('.inside');
const handle = document.querySelector('#handle');
const statusLine = document.querySelector('#status');
const flag = document.querySelector('#flag');
const copy = document.querySelector('#copy');
const inputs = [];
const startHint = statusLine.textContent;

function setDigit(input, digit) {
  input.value = String(digit);
  input.setAttribute('aria-valuenow', input.value);
  statusLine.textContent = startHint;
}

function step(input, direction) {
  const current = Number(input.value);
  setDigit(input, (current + direction + 10) % 10);
}

for (let index = 0; index < 3; index++) {
  const wheel = document.querySelector('#wheel').content.cloneNode(true);
  const input = wheel.querySelector('input');
  const up = wheel.querySelector('.up');
  const down = wheel.querySelector('.down');
  const label = 'digit ' + (index + 1);
  input.setAttribute('aria-label', label);
  up.setAttribute('aria-label', 'Increase ' + label);
  down.setAttribute('aria-label', 'Decrease ' + label);
  up.addEventListener('click', () => step(input, 1));
  down.addEventListener('click', () => step(input, -1));
  input.addEventListener('focus', () => input.select());
  input.addEventListener('click', () => input.select());
  input.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      event.preventDefault();
      step(input, event.key === 'ArrowUp' ? 1 : -1);
      input.select();
    }
  });
  input.addEventListener('input', () => {
    if (/^[0-9]$/.test(input.value)) {
      setDigit(input, input.value);
      (inputs[index + 1] || input).focus();
    } else {
      input.value = input.getAttribute('aria-valuenow');
    }
    document.activeElement.select();
  });
  input.addEventListener('paste', (event) => {
    const code = event.clipboardData.getData('text').trim();
    if (/^[0-9]{3}$/.test(code)) {
      event.preventDefault();
      inputs.forEach((field, position) => setDigit(field, code[position]));
      handle.focus();
    }
  });
  lock.append(wheel);
  inputs.push(input);
}

function pullHandle() {
  const code = inputs.map((input) => input.value).join('');
  const contents = decodeFlag(code);
  if (!contents.startsWith('she')) {
    door.classList.remove('held');
    void door.offsetWidth;
    door.classList.add('held');
    statusLine.textContent = 'Locked. Try another combination.';
    inputs[0].focus();
    return;
  }
  door.classList.remove('held');
  document.body.classList.add('open');
  flag.textContent = contents;
  inside.inert = false;
  door.inert = true;
  statusLine.textContent = 'The vault is open.';
  copy.focus();
}

handle.addEventListener('click', pullHandle);
document.addEventListener('keydown', (event) => {
  if (door.inert || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.key === 'Enter' && !event.target.closest('button')) {
    event.preventDefault();
    pullHandle();
  } else if (/^[0-9]$/.test(event.key) && !inputs.includes(event.target)) {
    event.preventDefault();
    setDigit(inputs[0], event.key);
    inputs[1].focus();
  }
});
copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(flag.textContent);
    statusLine.textContent = 'Flag copied.';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(flag);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    statusLine.textContent = 'Press Ctrl+C to copy the flag.';
  }
});

document.querySelector('#reset').addEventListener('click', () => {
  document.body.classList.remove('open');
  door.inert = false;
  inside.inert = true;
  flag.textContent = '';
  inputs.forEach((input) => setDigit(input, 0));
  inputs[0].focus();
});
