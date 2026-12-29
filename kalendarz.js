(function () {
  'use strict';

  var weekdays = ['Pn', 'Wt', 'Śr', 'Cz', 'Pt', 'So', 'Nd'];
  var active = null;

  function pad(value) {
    return String(value).padStart(2, '0');
  }

  function isoDate(date) {
    return date.getFullYear() + '-' + pad(date.getMonth() + 1) + '-' + pad(date.getDate());
  }

  function formatPL(date) {
    return pad(date.getDate()) + '.' + pad(date.getMonth() + 1) + '.' + date.getFullYear();
  }

  function parseISO(value) {
    var parts = String(value || '').split('-');
    if (parts.length !== 3) return null;
    var date = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return isNaN(date.getTime()) ? null : date;
  }

  function parsePL(value) {
    var match = String(value || '').trim().match(/^(\d{2})\.(\d{2})\.(\d{4})$/);
    if (!match) return null;
    var day = Number(match[1]);
    var month = Number(match[2]);
    var year = Number(match[3]);
    var date = new Date(year, month - 1, day);
    if (date.getFullYear() !== year || date.getMonth() !== month - 1 || date.getDate() !== day) return null;
    return date;
  }

  function setDate(input, date) {
    var field = input.closest('.calendar-field');
    var display = field.querySelector('input[type="text"]');
    var target = document.getElementById(input.getAttribute('data-target'));
    var button = field.querySelector('.calendar-hit');

    if (date) {
      var formatted = formatPL(date);
      input.value = isoDate(date);
      display.value = formatted;
      if (target) target.value = formatted;
      if (button) button.setAttribute('aria-label', 'Wybrano datę ' + formatted);
    } else {
      input.value = '';
      display.value = '';
      if (target) target.value = '';
      if (button) button.setAttribute('aria-label', button.getAttribute('data-label'));
    }
  }

  function syncFromTarget(input) {
    var target = document.getElementById(input.getAttribute('data-target'));
    if (!target) return;
    var date = parsePL(target.value);
    if (date) {
      setDate(input, date);
      return;
    }
    var field = input.closest('.calendar-field');
    var display = field.querySelector('input[type="text"]');
    var button = field.querySelector('.calendar-hit');
    input.value = '';
    if (display) display.value = '';
    if (button) button.setAttribute('aria-label', button.getAttribute('data-label'));
  }

  function zKalendarza(input) {
    var date = input.value ? parseISO(input.value) : null;
    setDate(input, date);
  }

  function closeCalendar(restoreFocus) {
    if (!active) return;
    var previous = active;
    active = null;
    previous.popup.hidden = true;
    if (previous.button) previous.button.setAttribute('aria-expanded', 'false');
    if (restoreFocus && previous.button) previous.button.focus();
  }

  function positionPopup(popup, x, y) {
    popup.hidden = false;
    var rect = popup.getBoundingClientRect();
    var left = Math.max(8, Math.min(x, window.innerWidth - rect.width - 8));
    var top = Math.max(8, Math.min(y, window.innerHeight - rect.height - 8));
    popup.style.left = left + 'px';
    popup.style.top = top + 'px';
  }

  function renderCalendar(popup, input, view) {
    var year = view.getFullYear();
    var month = view.getMonth();
    var first = new Date(year, month, 1);
    var offset = (first.getDay() + 6) % 7;
    var daysInMonth = new Date(year, month + 1, 0).getDate();
    var selectedISO = input.value;
    var todayISO = isoDate(new Date());
    var title = first.toLocaleDateString('pl-PL', { month: 'long', year: 'numeric' });

    var html = ''
      + '<div class="cal-header">'
      + '<button type="button" class="cal-nav" data-action="prev" aria-label="Poprzedni miesiąc">‹</button>'
      + '<div class="cal-title" aria-live="polite">' + title + '</div>'
      + '<button type="button" class="cal-nav" data-action="next" aria-label="Następny miesiąc">›</button>'
      + '</div>'
      + '<div class="cal-weekdays">';
    weekdays.forEach(function (day) {
      html += '<div>' + day + '</div>';
    });
    html += '</div><div class="cal-days">';

    for (var i = 0; i < offset; i += 1) {
      html += '<span class="cal-empty"></span>';
    }
    for (var day = 1; day <= daysInMonth; day += 1) {
      var date = new Date(year, month, day);
      var value = isoDate(date);
      var classes = 'cal-day';
      if (value === selectedISO) classes += ' selected';
      if (value === todayISO) classes += ' today';
      html += '<button type="button" class="' + classes + '" data-day="' + day + '" '
        + 'aria-label="' + formatPL(date) + '" aria-pressed="' + (value === selectedISO) + '">'
        + day + '</button>';
    }
    html += '</div>'
      + '<div class="cal-footer">'
      + '<button type="button" class="cal-today" data-action="today">Dzisiaj</button>'
      + '<button type="button" class="cal-clear" data-action="clear">Wyczyść</button>'
      + '</div>';

    popup.innerHTML = html;
    popup._view = view;
    popup._input = input;

    popup.onclick = function (event) {
      var button = event.target.closest('button');
      if (!button) return;
      event.stopPropagation();
      var action = button.getAttribute('data-action');
      var currentView = popup._view;

      if (action === 'prev') {
        currentView.setMonth(currentView.getMonth() - 1);
        renderCalendar(popup, input, currentView);
        var prevButton = popup.querySelector('[data-action="prev"]');
        if (prevButton) prevButton.focus();
        return;
      }
      if (action === 'next') {
        currentView.setMonth(currentView.getMonth() + 1);
        renderCalendar(popup, input, currentView);
        var nextButton = popup.querySelector('[data-action="next"]');
        if (nextButton) nextButton.focus();
        return;
      }
      if (action === 'today') {
        setDate(input, new Date());
        closeCalendar(true);
        return;
      }
      if (action === 'clear') {
        setDate(input, null);
        closeCalendar(true);
        return;
      }

      var selectedDay = button.getAttribute('data-day');
      if (selectedDay) {
        setDate(input, new Date(currentView.getFullYear(), currentView.getMonth(), Number(selectedDay)));
        closeCalendar(true);
      }
    };

    popup.onkeydown = function (event) {
      if (event.key === 'Escape') {
        event.preventDefault();
        closeCalendar(true);
        return;
      }
      var delta = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[event.key];
      if (!delta) return;
      var days = Array.prototype.slice.call(popup.querySelectorAll('.cal-day'));
      var index = days.indexOf(document.activeElement);
      if (index === -1) return;
      var next = days[index + delta];
      if (next) {
        event.preventDefault();
        next.focus();
      }
    };
  }

  function openCalendar(event, inputId) {
    var input = document.getElementById(inputId);
    if (!input) return;
    if (active && active.input === input) {
      closeCalendar(true);
      return;
    }
    if (active) closeCalendar(false);

    var field = input.closest('.calendar-field');
    var popup = field.querySelector('.calendar-popup');
    syncFromTarget(input);
    var selected = input.value ? parseISO(input.value) : new Date();
    var view = new Date(selected.getFullYear(), selected.getMonth(), 1);
    renderCalendar(popup, input, view);

    var rect = field.getBoundingClientRect();
    var x = event && event.clientX ? event.clientX : rect.left;
    var y = event && event.clientY ? event.clientY : rect.bottom;
    positionPopup(popup, x, y + 6);

    active = {
      input: input,
      popup: popup,
      button: field.querySelector('.calendar-hit')
    };
    if (active.button) active.button.setAttribute('aria-expanded', 'true');

    var focusDay = popup.querySelector('.cal-day.selected')
      || popup.querySelector('.cal-day.today')
      || popup.querySelector('.cal-day');
    if (focusDay) focusDay.focus();
  }

  document.addEventListener('click', function (event) {
    if (!active) return;
    if (active.popup.contains(event.target)) return;
    if (event.target.closest('.calendar-hit')) return;
    closeCalendar(false);
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && active) {
      var focusInside = active.popup.contains(document.activeElement) || document.activeElement === active.button;
      closeCalendar(focusInside);
    }
  });

  window.addEventListener('resize', function () {
    closeCalendar(false);
  });

  document.querySelectorAll('.calendar-field').forEach(function (field) {
    var input = field.querySelector('input[type="hidden"]');
    if (!input) return;
    syncFromTarget(input);
    var target = document.getElementById(input.getAttribute('data-target'));
    if (target) {
      target.addEventListener('input', function () {
        syncFromTarget(input);
      });
    }
  });

  window.otworzKalendarz = openCalendar;
  window.zKalendarza = zKalendarza;
  window.syncCalendarFromTarget = syncFromTarget;
})();
