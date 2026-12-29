const fs = require('fs');
const path = require('path');
const vm = require('vm');

const code = fs.readFileSync(path.join(__dirname, 'kalendarz.js'), 'utf8');
const listeners = {};
const display = { value: '' };
const target = { value: '', addEventListener: () => {} };
const buttonAttrs = {
  'data-label': 'Wybierz datę z kalendarza',
  'aria-label': 'Wybierz datę z kalendarza',
  'aria-expanded': 'false',
};
let buttonFocusCount = 0;
const button = {
  getAttribute: (name) => buttonAttrs[name],
  setAttribute: (name, value) => { buttonAttrs[name] = value; },
  focus: () => {
    buttonFocusCount += 1;
    document.activeElement = button;
  },
};
const focusDay = {
  focus: () => { document.activeElement = focusDay; },
};
const popup = {
  hidden: true,
  style: {},
  innerHTML: '',
  getBoundingClientRect: () => ({ width: 280, height: 278 }),
  querySelector: (selector) => (selector.startsWith('.cal-day') ? focusDay : null),
  querySelectorAll: () => [],
  contains: (element) => element === focusDay,
};
const field = {
  querySelector: (selector) => {
    if (selector === 'input[type="text"]') return display;
    if (selector === 'input[type="hidden"]') return input;
    if (selector === '.calendar-hit') return button;
    if (selector === '.calendar-popup') return popup;
    return null;
  },
  getBoundingClientRect: () => ({ left: 134, bottom: 445, width: 120, height: 30 }),
};
const input = {
  id: 'kalendarz',
  value: '',
  getAttribute: (name) => (name === 'data-target' ? 'target' : null),
  closest: () => field,
};

global.document = {
  activeElement: null,
  getElementById: (id) => ({ target, display, kalendarz: input }[id] || null),
  querySelector: () => button,
  querySelectorAll: () => [],
  addEventListener: (type, handler) => { listeners[type] = handler; },
};
global.window = {
  innerWidth: 1366,
  innerHeight: 768,
  addEventListener: () => {},
};

vm.runInThisContext(code);

target.value = '12.03.2026';
window.syncCalendarFromTarget(input);
if (input.value !== '2026-03-12' || display.value !== '12.03.2026') {
  throw new Error('target synchronization failed');
}
if (buttonAttrs['aria-label'] !== 'Wybrano datę 12.03.2026') {
  throw new Error('synchronized accessible name failed');
}

target.value = '';
window.syncCalendarFromTarget(input);
if (input.value !== '' || display.value !== '') {
  throw new Error('target clear synchronization failed');
}

input.value = '2026-12-20';
window.zKalendarza(input);
if (target.value !== '20.12.2026' || display.value !== '20.12.2026') {
  throw new Error('select failed');
}
if (buttonAttrs['aria-label'] !== 'Wybrano datę 20.12.2026') {
  throw new Error('selected accessible name failed');
}

input.value = '';
window.zKalendarza(input);
if (target.value !== '' || display.value !== '') {
  throw new Error('clear failed');
}
if (buttonAttrs['aria-label'] !== 'Wybierz datę z kalendarza') {
  throw new Error('cleared accessible name failed');
}

window.otworzKalendarz({ clientX: 240, clientY: 430 }, 'kalendarz');
if (popup.hidden || popup.style.left !== '240px' || popup.style.top !== '436px') {
  throw new Error('popup positioning failed');
}
if (buttonAttrs['aria-expanded'] !== 'true') {
  throw new Error('popup expanded state failed');
}

buttonFocusCount = 0;
document.activeElement = { id: 'other-input' };
listeners.keydown({ key: 'Escape', preventDefault: () => {} });
if (!popup.hidden || buttonFocusCount !== 0) {
  throw new Error('escape outside popup stole focus');
}

window.otworzKalendarz({ clientX: 240, clientY: 430 }, 'kalendarz');
buttonFocusCount = 0;
document.activeElement = focusDay;
listeners.keydown({ key: 'Escape', preventDefault: () => {} });
if (!popup.hidden || buttonFocusCount !== 1) {
  throw new Error('escape inside popup did not restore focus');
}

console.log('Calendar sync, positioning, and focus: OK');
