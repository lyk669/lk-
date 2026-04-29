const HISTORY_KEY = "route_history_stack";
const MAX_STACK_SIZE = 200;

function readStack() {
  try {
    const raw = sessionStorage.getItem(HISTORY_KEY) || "[]";
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeStack(stack) {
  sessionStorage.setItem(HISTORY_KEY, JSON.stringify(stack));
}

export function recordRoute(fullPath) {
  if (!fullPath) return;
  const stack = readStack();
  const last = stack[stack.length - 1];
  if (last === fullPath) return;
  stack.push(fullPath);
  if (stack.length > MAX_STACK_SIZE) {
    stack.splice(0, stack.length - MAX_STACK_SIZE);
  }
  writeStack(stack);
}

export function popToPreviousRoute() {
  const stack = readStack();
  if (stack.length <= 1) return null;
  stack.pop(); // 当前页面
  while (stack.length > 0 && ["/login", "/register"].includes(stack[stack.length - 1])) {
    stack.pop();
  }
  const previous = stack[stack.length - 1] || null;
  writeStack(stack);
  return previous;
}

export function clearRouteHistory() {
  sessionStorage.removeItem(HISTORY_KEY);
}

