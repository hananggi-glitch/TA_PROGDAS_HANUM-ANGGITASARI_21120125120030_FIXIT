# queue_stack.py
from collections import deque

class ReportQueue:
    def __init__(self):
        self._q = deque()

    def enqueue(self, item):
        self._q.append(item)

    def dequeue(self):
        return self._q.popleft() if self._q else None

    def peek(self):
        return self._q[0] if self._q else None

    def is_empty(self):
        return len(self._q) == 0

    def size(self):
        return len(self._q)

# Status stack (small wrapper if want undo in-memory)
class StatusStack:
    def __init__(self):
        self._stack = []

    def push(self, s):
        self._stack.append(s)

    def pop(self):
        return self._stack.pop() if self._stack else None

    def peek(self):
        return self._stack[-1] if self._stack else None

    def is_empty(self):
        return len(self._stack) == 0
