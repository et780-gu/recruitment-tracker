"""Design-exact screens.

Each screen is the designer's HTML from the Claude Design canvas (views/templates), filled with live data by
a small template engine and mounted with one Streamlit custom component. Clicks on elements marked
data-act come back to Python as events, so the existing services (inventory, ranking, résumé match and
polish, tracker, outreach) do the work.

Template syntax (the design canvas's own): {{path}} inserts an escaped value, {{!path}} inserts trusted
markup built in Python, <sc-for list="{{path}}" as="x"> repeats, <sc-if value="{{path}}"> shows when truthy.
onClick/onChange/onScroll="{{path}}" become data-act/data-change/data-scroll attributes.
Never pass posting text or user input through {{!...}}: it is the only unescaped form.
"""
from functools import lru_cache
from html import escape
from pathlib import Path
import re

import streamlit as st

TEMPLATES = Path(__file__).resolve().parent / "templates"
TOKEN = re.compile(r'<sc-for\s+list="\{\{([^}]*)\}\}"\s+as="(\w+)"[^>]*>|</sc-for>|<sc-if\s+value="\{\{([^}]*)\}\}"[^>]*>|</sc-if>')
EVENT_ATTR = re.compile(r'\s(onClick|onChange|onScroll)="\{\{([^}]*)\}\}"')
BOOL_ATTR = re.compile(r'\s(checked|disabled|selected)="\{\{([^}]*)\}\}"')
VALUE = re.compile(r"\{\{(!?)([^}]*)\}\}")
EVENT_NAME = {"onClick": "data-act", "onChange": "data-change", "onScroll": "data-scroll"}


def lookup(scope, path):
    path = path.strip()
    if path in ("true", "false"):
        return path == "true"
    value = scope
    for part in path.split("."):
        if isinstance(value, dict):
            value = value.get(part)
        else:
            value = getattr(value, part, None)
        if value is None:
            return None
    return value


@lru_cache(maxsize=64)
def parse(text):
    """Turn template text into a tree: str chunks, ('for', path, name, children), ('if', path, children)."""
    root, stack, pos = [], [], 0
    current = root
    for match in TOKEN.finditer(text):
        current.append(text[pos:match.start()])
        pos = match.end()
        token = match.group(0)
        if token.startswith("<sc-for"):
            node = ("for", match.group(1), match.group(2), [])
        elif token.startswith("<sc-if"):
            node = ("if", match.group(3), [])
        else:
            current = stack.pop()
            continue
        current.append(node)
        stack.append(current)
        current = node[-1]
    current.append(text[pos:])
    if stack:
        raise ValueError("Unclosed sc-for or sc-if in template")
    return tuple(_freeze(n) for n in root)


def _freeze(node):
    if isinstance(node, str):
        return node
    return node[:-1] + (tuple(_freeze(n) for n in node[-1]),)


def _chunk(text, scope):
    def event(m):
        value = lookup(scope, m.group(2))
        return f' {EVENT_NAME[m.group(1)]}="{escape(str(value), quote=True)}"' if value else ""

    def boolean(m):
        return f" {m.group(1)}" if lookup(scope, m.group(2)) else ""

    def value(m):
        v = lookup(scope, m.group(2))
        if v is None or v is False:
            return ""
        return str(v) if m.group(1) else escape(str(v), quote=True)

    text = EVENT_ATTR.sub(event, text)
    text = BOOL_ATTR.sub(boolean, text)
    return VALUE.sub(value, text)


def _render(nodes, scope):
    out = []
    for node in nodes:
        if isinstance(node, str):
            out.append(_chunk(node, scope))
        elif node[0] == "for":
            for index, item in enumerate(lookup(scope, node[1]) or ()):
                out.append(_render(node[3], {**scope, node[2]: item, "index": index}))
        elif lookup(scope, node[1]):
            out.append(_render(node[2], scope))
    return "".join(out)


@lru_cache(maxsize=64)
def template(name):
    return (TEMPLATES / f"{name}.html").read_text(encoding="utf-8")


@lru_cache(maxsize=16)
def stylesheet(name):
    return (TEMPLATES / f"{name}.css").read_text(encoding="utf-8")


def render(template_name, /, **vals):
    return _render(parse(template(template_name)), vals)


def html_escape(value):
    return escape(str(value), quote=True)


JS = r"""
export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  let st = parentElement.__ia;
  if (!st) {
    st = parentElement.__ia = { html: null };
    const root = document.createElement('div');
    root.className = 'ia-root';
    parentElement.appendChild(root);
    st.root = root;
    root.addEventListener('click', (e) => click(e, st));
    root.addEventListener('change', (e) => change(e, st));
    root.addEventListener('keydown', (e) => {
      const t = e.target.closest('[data-enter-act]');
      if (t && e.key === 'Enter') { e.preventDefault(); send(st, t.getAttribute('data-enter-act'), t.getAttribute('data-arg')); }
    });
    root.addEventListener('focusout', (e) => {
      const t = e.target.closest('[data-blur-act]');
      if (t && t.value !== t.defaultValue) send(st, t.getAttribute('data-blur-act'), t.getAttribute('data-arg'));
    });
  }
  st.send = setTriggerValue;
  if (st.html !== data.html) {
    const today = snapshotToday(st.root);
    const boardScroll = st.root.querySelector('[data-retain-scroll]')?.scrollLeft;
    st.todayDialog?.abort();
    st.html = data.html;
    st.root.innerHTML = data.html;
    st.busy = false;
    restoreToday(st, today);
    const board = st.root.querySelector('[data-retain-scroll]');
    if (board && boardScroll !== undefined) board.scrollLeft = boardScroll;
    if (st.reveal) {
      revealSelection(st.root.querySelector(st.reveal));
      st.reveal = null;
    }
    refresh(st);
    watchMore(st);
  }
}

const compactToday = () => window.matchMedia('(width < 760px)');

function snapshotToday(root) {
  if (!root.querySelector('[data-today]')) return null;
  const search = root.querySelector('input[name="q"]');
  const focus = root.getRootNode().activeElement;
  const active = root.contains(focus) ? focus : null;
  const action = active?.closest('[data-act], [data-change]');
  const dialog = root.querySelector('.td-dialog[open]');
  return {
    filters: root.querySelector('[data-today-filters]').getAttribute('aria-expanded'),
    navScroll: root.querySelector('.td-nav').scrollLeft,
    search: { value: search.value, initial: search.defaultValue, focused: active === search },
    action: action && { act: action.dataset.act, change: action.dataset.change, arg: action.dataset.arg },
    dialogScroll: dialog?.scrollTop || 0,
    roleScroll: root.querySelector('.td-detail-slot')?.scrollTop || 0,
    role: root.querySelector('[data-today-role]')?.dataset.todayRole
  };
}

function restoreToday(st, previous) {
  const root = st.root;
  if (!root.querySelector('[data-today]')) { st.todayRole = null; return; }
  const role = root.querySelector('[data-today-role]')?.dataset.todayRole;
  if (st.todayRole === role) showTodayRole(st, previous?.dialogScroll || 0);
  if (previous) {
    root.querySelector('[data-today-filters]').setAttribute('aria-expanded', previous.filters);
    root.querySelector('.td-nav').scrollLeft = previous.navScroll;
    const search = root.querySelector('input[name="q"]');
    if (search.defaultValue === previous.search.initial) search.value = previous.search.value;
    if (previous.search.focused) search.focus({ preventScroll: true });
    const action = previous.action;
    if (action) {
      const match = [...root.querySelectorAll('[data-act], [data-change]')].find(({ dataset }) =>
        dataset.act === action.act && dataset.change === action.change && dataset.arg === action.arg);
      const target = match?.querySelector('input') || match;
      if (target) target.focus({ preventScroll: true });
      else if (action.act === 'reset') {
        const toggle = root.querySelector('[data-today-filters]');
        (toggle.offsetWidth ? toggle : root.querySelector('.td-sponsor button'))?.focus({ preventScroll: true });
      }
    }
    const slot = root.querySelector('.td-detail-slot');
    if (slot && previous.role === role) slot.scrollTop = previous.roleScroll;
  }
}

function showTodayRole(st, scrollTop = 0) {
  const media = compactToday();
  const dialog = st.root.querySelector('.td-dialog');
  const detail = st.root.querySelector('[data-today-role]');
  if (!media.matches || !dialog || !detail || dialog.open || detail.dataset.todayRole !== st.todayRole) return false;
  const slot = detail.parentElement;
  const controller = st.todayDialog = new AbortController();
  const options = { signal: controller.signal };
  dialog.append(detail);
  dialog.addEventListener('close', () => {
    controller.abort();
    slot.append(detail);
    const card = [...st.root.querySelectorAll('[data-today-pick]')].find(el => el.dataset.todayPick === st.todayRole);
    st.todayRole = null;
    card?.focus({ preventScroll: true });
  }, options);
  media.addEventListener('change', () => dialog.close(), options);
  dialog.showModal();
  dialog.scrollTop = scrollTop;
  return true;
}

function revealSelection(target) {
  if (!target) return;
  target.focus({ preventScroll: true });
  target.scrollIntoView({ block: 'start', behavior: 'instant' });
}

function collect(root) {
  const fields = {};
  root.querySelectorAll('input[name], select[name], textarea[name]').forEach((el) => {
    if (el.type === 'file') return;
    if (el.type === 'checkbox') fields[el.name] = el.checked;
    else if (el.type === 'radio') { if (el.checked) fields[el.name] = el.value; }
    else fields[el.name] = el.value;
  });
  root.querySelectorAll('[data-group]').forEach((g) => {
    const vals = [...g.querySelectorAll('[data-val].on')].map((b) => b.getAttribute('data-val'));
    fields[g.getAttribute('data-group')] = g.getAttribute('data-mode') === 'multi' ? vals : (vals[0] ?? null);
  });
  root.querySelectorAll('[data-counter]').forEach((c) => {
    fields[c.getAttribute('data-counter')] = Number(c.getAttribute('data-value'));
  });
  return fields;
}

function send(st, act, arg, extra) {
  if (!act) return;
  st.send('event', Object.assign({ act, arg: arg ?? null, fields: collect(st.root), n: Date.now() }, extra || {}));
}

function click(e, st) {
  const root = st.root;
  const filters = e.target.closest('[data-today-filters]');
  if (filters) {
    filters.setAttribute('aria-expanded', filters.getAttribute('aria-expanded') !== 'true');
    return;
  }
  if (e.target.closest('[data-today-filter-done]')) {
    const toggle = root.querySelector('[data-today-filters]');
    toggle.setAttribute('aria-expanded', 'false');
    toggle.focus();
    return;
  }
  const todayCard = e.target.closest('[data-today-pick]');
  if (todayCard && compactToday().matches) {
    st.todayRole = todayCard.dataset.todayPick;
    if (showTodayRole(st)) return;
  }
  const copy = e.target.closest('[data-copy]');
  if (copy) {
    e.preventDefault();
    const from = copy.getAttribute('data-copy-from');
    const text = from ? (root.querySelector(from)?.innerText ?? '') : copy.getAttribute('data-copy');
    const done = () => { const l = copy.getAttribute('data-copied') || 'Copied'; copy.textContent = l; };
    try { navigator.clipboard.writeText(text).then(done, done); } catch (err) { done(); }
    return;
  }
  const pill = e.target.closest('[data-val]');
  const group = pill && pill.closest('[data-group]');
  if (pill && group) {
    e.preventDefault();
    const multi = group.getAttribute('data-mode') === 'multi';
    const max = Number(group.getAttribute('data-max') || 0);
    if (multi) {
      const on = group.querySelectorAll('[data-val].on').length;
      if (!pill.classList.contains('on') && max && on >= max) { flash(group); return; }
      pill.classList.toggle('on');
    } else {
      group.querySelectorAll('[data-val]').forEach((b) => b.classList.remove('on'));
      pill.classList.add('on');
    }
    pill.setAttribute('aria-pressed', pill.classList.contains('on'));
    refresh(st);
    return;
  }
  const step = e.target.closest('[data-step]');
  if (step) {
    e.preventDefault();
    const c = step.closest('[data-counter]');
    const v = Math.max(Number(c.getAttribute('data-min')), Math.min(Number(c.getAttribute('data-max')), Number(c.getAttribute('data-value')) + Number(step.getAttribute('data-step'))));
    c.setAttribute('data-value', v);
    c.querySelector('[data-counter-value]').textContent = v;
    refresh(st);
    return;
  }
  const dl = e.target.closest('[data-download]');
  if (dl) {
    e.preventDefault();
    const src = root.querySelector(dl.getAttribute('data-source'));
    const blob = new Blob([src ? src.textContent : ''], { type: dl.getAttribute('data-type') || 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = dl.getAttribute('data-download');
    document.body.appendChild(a); a.click(); a.remove();
    return;
  }
  const pr = e.target.closest('[data-print]');
  if (pr) {
    e.preventDefault();
    const src = root.querySelector(pr.getAttribute('data-print'));
    const w = window.open('', '_blank');
    if (!w) return;
    w.document.write('<!doctype html><html><head><title>' + (pr.getAttribute('data-title') || 'Resume') + '</title>' +
      '<style>body{margin:40px;font-family:Georgia,serif;color:#0B0D12}@page{margin:18mm}</style></head><body>' + (src ? src.innerHTML : '') + '</body></html>');
    w.document.close(); w.focus(); setTimeout(() => w.print(), 300);
    return;
  }
  const jump = e.target.closest('a[href^="#"]');
  if (jump && jump.getAttribute('href').length > 1 && !jump.hasAttribute('data-act')) {
    e.preventDefault();
    root.querySelector(jump.getAttribute('href'))?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }
  const act = e.target.closest('[data-act]');
  if (act && !act.closest('[data-change]')) {
    if (act.tagName === 'A' || act.tagName === 'BUTTON') e.preventDefault();
    if (act.hasAttribute('disabled')) return;
    if (act.type === 'file') return;
    if (act.closest('[data-more]')) {
      if (st.busy) return;
      st.busy = true;
    }
    const fileFor = act.getAttribute('data-file-for');
    if (fileFor) { root.querySelector(fileFor)?.click(); return; }
    if (act.dataset.reveal && window.innerWidth < Number(act.dataset.revealBelow)) {
      const target = root.querySelector(act.dataset.reveal);
      if (target?.dataset.selected === act.getAttribute('data-act')) {
        revealSelection(target);
        return;
      }
      st.reveal = act.dataset.reveal;
    }
    send(st, act.getAttribute('data-act'), act.getAttribute('data-arg'));
  }
}

function change(e, st) {
  const el = e.target;
  if (el.type === 'file' && el.getAttribute('data-act')) {
    const file = el.files && el.files[0];
    if (!file) return;
    const limit = Number(el.getAttribute('data-max-bytes') || 2097152);
    if (file.size > limit) {
      const err = st.root.querySelector(el.getAttribute('data-error') || '#file-error');
      if (err) err.textContent = 'That file is larger than ' + Math.round(limit / 1048576) + ' MB. Try a smaller PDF, DOCX or TXT.';
      el.value = '';
      return;
    }
    const reader = new FileReader();
    reader.onload = () => send(st, el.getAttribute('data-act'), el.getAttribute('data-arg'),
      { file: { name: file.name, size: file.size, b64: String(reader.result).split(',')[1] || '' } });
    reader.readAsDataURL(file);
    return;
  }
  const ch = el.closest('[data-change]');
  if (ch) send(st, ch.getAttribute('data-change'), ch.getAttribute('data-arg'), { checked: !!el.checked, value: el.value });
}

function flash(el) {
  el.animate([{ transform: 'translateX(0)' }, { transform: 'translateX(-4px)' }, { transform: 'translateX(4px)' }, { transform: 'translateX(0)' }], { duration: 220 });
}

// Live summaries for screens that edit several answers before saving (Personalize, Settings).
function refresh(st) {
  const root = st.root;
  const f = collect(root);
  root.querySelectorAll('[data-bind]').forEach((el) => {
    const v = f[el.getAttribute('data-bind')];
    const text = Array.isArray(v) ? v.join(', ') : (v ?? '');
    el.textContent = text || el.getAttribute('data-empty') || 'Any';
  });
  const fit = root.querySelector('[data-fit]');
  if (fit && f.chats !== undefined) {
    const roles = Number(f.roles || 10), chats = Number(f.chats || 0);
    const need = chats * 45 + roles * 6 + 45;
    const cap = { '2–4': 240, '5–8': 480, '9+': 900 }[f.hours] || 480;
    fit.textContent = need <= cap
      ? 'This plan fits the time you have. We allow about 45 minutes per coffee chat, including prep and a thank-you note.'
      : 'This plan needs about ' + Math.round(need / 60) + ' hours, more than the time you chose. Consider fewer chats or roles.';
  }
}

function watchMore(st) {
  if (st.io) st.io.disconnect();
  const sentinel = st.root.querySelector('[data-more]');
  if (!sentinel || !('IntersectionObserver' in window)) return;
  st.io = new IntersectionObserver((entries) => {
    if (entries.some((x) => x.isIntersecting) && !st.busy) {
      st.busy = true;
      send(st, sentinel.getAttribute('data-more'));
    }
  }, { rootMargin: '400px' });
  st.io.observe(sentinel);
}
"""

BASE_CSS = """
:host { display: block; }
.ia-root { font-family: Inter, system-ui, sans-serif; line-height: normal; font-size: 16px; letter-spacing: normal; text-align: left; -webkit-font-smoothing: antialiased; }
.ia-root button, .ia-root [data-act], .ia-root [data-val], .ia-root [data-step], .ia-root [data-copy] { cursor: pointer; }
.ia-root [data-act][disabled] { cursor: default; opacity: .55; }
:where(.ia-root) a { color: #2B4CFF; }
:where(.ia-root) a:hover { color: #1A34C8; }
.ia-root input, .ia-root select, .ia-root textarea { font: inherit; color: inherit; box-sizing: border-box; }
.ia-root :focus-visible { outline: 2px solid #2B4CFF; outline-offset: 2px; }
"""

_screen = st.components.v2.component("internship_assistant_screen", js=JS,
                                     css=BASE_CSS + stylesheet("responsive"), isolate_styles=True)

PAGE_CSS = """
<style>
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }
.block-container { max-width: none !important; padding: 0 !important; }
[data-testid="stElementContainer"]:has(> div > [data-testid="stMarkdownContainer"] > style) { display: none; }
.block-container [data-testid="stVerticalBlock"] { gap: 0 !important; }
</style>
"""


def screen(html, key, on_event=None):
    """Mount a screen. Clicks call on_event(event) in a callback, before the next run draws the page,
    so every click costs one run. Handlers change data and may call nav(page); they never call st.rerun."""
    st.markdown(PAGE_CSS, unsafe_allow_html=True)

    def dispatch():
        value = st.session_state.get(key)
        event = value.get("event") if hasattr(value, "get") else None
        if event and on_event:
            on_event(event)

    _screen(key=key, data={"html": html}, on_event_change=dispatch)


def nav(page, **params):
    """Ask app.py to open another page at the start of the next run (st.switch_page can't run in a callback)."""
    st.session_state["_nav"] = (page, params)
