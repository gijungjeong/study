// ── 색상 팔레트 (12색) ──
const COLORS = [
  '#f44336', '#e91e63', '#9c27b0', '#3f51b5',
  '#2196f3', '#00bcd4', '#009688', '#4caf50',
  '#ff9800', '#795548', '#607d8b', '#ff5722',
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
  renderTodoList();
  renderCalendar();
}

// ── 할 일 목록 렌더링 ──
function renderTodoList() {
  todoList.innerHTML = '';

  const sorted = [...todos].sort((a, b) => a.date.localeCompare(b.date));

  sorted.forEach((todo) => {
    const li = document.createElement('li');
    li.className = 'todo-item';

    const dot = document.createElement('span');
    dot.className = `todo-color-dot color-${todo.colorIdx}`;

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

  // 해당 월의 할 일 맵 생성 (date -> [colorIdx, ...])
  const todoMap = {};
  todos.forEach((todo) => {
    if (!todoMap[todo.date]) todoMap[todo.date] = [];
    todoMap[todo.date].push(todo.colorIdx);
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

function createDayCell(day, isOtherMonth, dow, isToday, colorIdxList) {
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

  if (colorIdxList && colorIdxList.length > 0) {
    const dots = document.createElement('div');
    dots.className = 'dots';
    colorIdxList.forEach((idx) => {
      const dot = document.createElement('span');
      dot.className = `dot color-${idx}`;
      dots.appendChild(dot);
    });
    cell.appendChild(dots);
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

// ── 초기 렌더링 ──
render();
