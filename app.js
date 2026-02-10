// ── 색상 팔레트 (Google Calendar 12색) ──
const COLORS = [
  '#d50000', '#e67c73', '#f4511e', '#f6bf26',
  '#33b679', '#0b8043', '#039be5', '#3f51b5',
  '#7986cb', '#8e24aa', '#616161', '#a79b8e',
];

// ── 상태 ──
let todos = JSON.parse(localStorage.getItem('todos') || '[]');
let colorIndex = parseInt(localStorage.getItem('colorIndex') || '0', 10);
let currentDate = new Date();

// ── DOM 요소 ──
const form = document.getElementById('todo-form');
const input = document.getElementById('todo-input');
const dateInput = document.getElementById('todo-date');
const todoList = document.getElementById('todo-list');
const calendarTitle = document.getElementById('calendar-title');
const calendarDays = document.getElementById('calendar-days');
const prevBtn = document.getElementById('prev-month');
const nextBtn = document.getElementById('next-month');
const todayBtn = document.getElementById('today-btn');
const deadlineSection = document.getElementById('deadline-section');

// 오늘 날짜를 기본값으로 설정
dateInput.valueAsDate = new Date();

// ── 할 일 추가 ──
form.addEventListener('submit', (e) => {
  e.preventDefault();
  const text = input.value.trim();
  const date = dateInput.value;
  if (!text || !date) return;

  const todo = {
    id: Date.now(),
    text,
    date,
    colorIdx: colorIndex % COLORS.length,
    completed: false,
  };

  colorIndex++;
  localStorage.setItem('colorIndex', colorIndex);

  todos.push(todo);
  save();
  input.value = '';
  render();
});

// ── 저장 ──
function save() {
  localStorage.setItem('todos', JSON.stringify(todos));
}

// ── 전체 렌더링 ──
function render() {
  renderDeadlines();
  renderTodoList();
  renderCalendar();
}

// ── 마감 임박 렌더링 ──
function renderDeadlines() {
  deadlineSection.innerHTML = '';

  const today = new Date();
  today.setHours(0, 0, 0, 0);

  const incompleteTodos = todos.filter((t) => !t.completed);

  // 1일 이내 (오늘 포함 ~ 내일까지)
  const in1Day = incompleteTodos.filter((t) => {
    const d = parseDate(t.date);
    const diff = d - today;
    return diff >= 0 && diff <= 1 * 24 * 60 * 60 * 1000;
  }).sort((a, b) => a.date.localeCompare(b.date));

  // 7일 이내 (2일~7일)
  const in7Days = incompleteTodos.filter((t) => {
    const d = parseDate(t.date);
    const diff = d - today;
    return diff > 1 * 24 * 60 * 60 * 1000 && diff <= 7 * 24 * 60 * 60 * 1000;
  }).sort((a, b) => a.date.localeCompare(b.date));

  if (in1Day.length > 0) {
    const group = document.createElement('div');
    group.className = 'deadline-group';

    const title = document.createElement('div');
    title.className = 'deadline-group-title urgent';
    title.textContent = '1일 이내 마감';
    group.appendChild(title);

    in1Day.forEach((todo) => {
      group.appendChild(createDeadlineItem(todo));
    });

    deadlineSection.appendChild(group);
  }

  if (in7Days.length > 0) {
    const group = document.createElement('div');
    group.className = 'deadline-group';

    const title = document.createElement('div');
    title.className = 'deadline-group-title soon';
    title.textContent = '7일 이내 마감';
    group.appendChild(title);

    in7Days.forEach((todo) => {
      group.appendChild(createDeadlineItem(todo));
    });

    deadlineSection.appendChild(group);
  }
}

function createDeadlineItem(todo) {
  const item = document.createElement('div');
  item.className = 'deadline-item';

  const dot = document.createElement('span');
  dot.className = 'deadline-dot';
  dot.style.backgroundColor = COLORS[todo.colorIdx];

  const text = document.createElement('span');
  text.className = 'deadline-text';
  text.textContent = todo.text;

  const date = document.createElement('span');
  date.className = 'deadline-date';
  date.textContent = formatDate(todo.date);

  item.appendChild(dot);
  item.appendChild(text);
  item.appendChild(date);

  return item;
}

// ── 할 일 목록 렌더링 ──
function renderTodoList() {
  todoList.innerHTML = '';

  const sorted = [...todos].sort((a, b) => {
    if (a.completed !== b.completed) return a.completed ? 1 : -1;
    return a.date.localeCompare(b.date);
  });

  sorted.forEach((todo) => {
    const li = document.createElement('li');
    li.className = 'todo-item';

    const dot = document.createElement('span');
    dot.className = 'todo-color-dot';
    dot.style.backgroundColor = COLORS[todo.colorIdx];

    const text = document.createElement('span');
    text.className = `todo-text${todo.completed ? ' completed' : ''}`;
    text.textContent = todo.text;

    const date = document.createElement('span');
    date.className = 'todo-date';
    date.textContent = formatDate(todo.date);

    const actions = document.createElement('div');
    actions.className = 'todo-actions';

    const completeBtn = document.createElement('button');
    completeBtn.className = 'btn-complete';
    completeBtn.textContent = todo.completed ? '↩' : '✓';
    completeBtn.title = todo.completed ? '되돌리기' : '완료';
    completeBtn.addEventListener('click', () => toggleComplete(todo.id));

    const deleteBtn = document.createElement('button');
    deleteBtn.className = 'btn-delete';
    deleteBtn.textContent = '✕';
    deleteBtn.title = '삭제';
    deleteBtn.addEventListener('click', () => deleteTodo(todo.id));

    actions.appendChild(completeBtn);
    actions.appendChild(deleteBtn);

    li.appendChild(dot);
    li.appendChild(text);
    li.appendChild(date);
    li.appendChild(actions);
    todoList.appendChild(li);
  });
}

// ── 완료 토글 ──
function toggleComplete(id) {
  const todo = todos.find((t) => t.id === id);
  if (todo) {
    todo.completed = !todo.completed;
    save();
    render();
  }
}

// ── 삭제 ──
function deleteTodo(id) {
  todos = todos.filter((t) => t.id !== id);
  save();
  render();
}

// ── 캘린더 렌더링 ──
function renderCalendar() {
  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();

  calendarTitle.textContent = `${year}년 ${month + 1}월`;

  const firstDay = new Date(year, month, 1);
  const lastDay = new Date(year, month + 1, 0);
  const startDow = firstDay.getDay();
  const totalDays = lastDay.getDate();

  const today = new Date();
  const todayStr = formatISO(today);

  // 미완료 항목만 캘린더에 표시
  const todoMap = {};
  todos.forEach((todo) => {
    if (todo.completed) return;
    if (!todoMap[todo.date]) todoMap[todo.date] = [];
    todoMap[todo.date].push(todo);
  });

  calendarDays.innerHTML = '';

  // 이전 달 빈칸
  const prevLastDay = new Date(year, month, 0).getDate();
  for (let i = startDow - 1; i >= 0; i--) {
    const day = prevLastDay - i;
    const cell = createDayCell(day, true, -1);
    calendarDays.appendChild(cell);
  }

  // 현재 달
  for (let d = 1; d <= totalDays; d++) {
    const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    const isToday = dateStr === todayStr;
    const dow = new Date(year, month, d).getDay();
    const cell = createDayCell(d, false, dow, isToday, todoMap[dateStr]);
    calendarDays.appendChild(cell);
  }

  // 다음 달 빈칸 (6주 기준 채우기)
  const totalCells = startDow + totalDays;
  const remaining = (7 - (totalCells % 7)) % 7;
  for (let i = 1; i <= remaining; i++) {
    const cell = createDayCell(i, true, -1);
    calendarDays.appendChild(cell);
  }
}

const MAX_VISIBLE_EVENTS = 3;

function createDayCell(day, isOtherMonth, dow, isToday, todosForDay) {
  const cell = document.createElement('div');
  cell.className = 'calendar-day';

  if (isOtherMonth) cell.classList.add('other-month');
  if (isToday) cell.classList.add('today');
  if (dow === 0) cell.classList.add('sunday');
  if (dow === 6) cell.classList.add('saturday');

  const num = document.createElement('span');
  num.className = 'day-number';
  num.textContent = day;
  cell.appendChild(num);

  if (todosForDay && todosForDay.length > 0) {
    const chips = document.createElement('div');
    chips.className = 'event-chips';

    const visible = todosForDay.slice(0, MAX_VISIBLE_EVENTS);
    visible.forEach((todo) => {
      const chip = document.createElement('div');
      chip.className = `event-chip gc-${todo.colorIdx}`;
      chip.textContent = todo.text;
      chip.title = todo.text;
      chips.appendChild(chip);
    });

    if (todosForDay.length > MAX_VISIBLE_EVENTS) {
      const more = document.createElement('div');
      more.className = 'event-more';
      more.textContent = `+${todosForDay.length - MAX_VISIBLE_EVENTS}개 더`;
      chips.appendChild(more);
    }

    cell.appendChild(chips);
  }

  return cell;
}

// ── 월 이동 ──
prevBtn.addEventListener('click', () => {
  currentDate.setMonth(currentDate.getMonth() - 1);
  renderCalendar();
});

nextBtn.addEventListener('click', () => {
  currentDate.setMonth(currentDate.getMonth() + 1);
  renderCalendar();
});

todayBtn.addEventListener('click', () => {
  currentDate = new Date();
  renderCalendar();
});

// ── 유틸 ──
function formatDate(dateStr) {
  const [y, m, d] = dateStr.split('-');
  return `${parseInt(m)}/${parseInt(d)}`;
}

function formatISO(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function parseDate(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number);
  return new Date(y, m - 1, d);
}

// ── 초기 렌더링 ──
render();
