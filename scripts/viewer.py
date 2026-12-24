"""Generate one offline HTML document. No CDN, remote fonts, fetch or embedded screenshots."""
import html
import json
from pathlib import Path


def render(book):
    base = Path(__file__).resolve().parent
    css = (base/'viewer.css').read_text(encoding='utf-8')
    js = (base/'viewer.js').read_text(encoding='utf-8')
    raw = json.dumps(book, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    title = html.escape(book['app'])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' file: data:; base-uri 'none'; form-action 'none'">
<link rel="icon" href="data:,"><title>{title} · 产品知识库</title><style>{css}</style></head>
<body><header><div class="brand"><span class="logo">↳</span><div><small>产品知识库　/　单 App</small><h1>{title}</h1></div></div>
<nav aria-label="查看维度"><button data-tab="pages">页面层级</button><button data-tab="features">业务功能</button>
<button data-tab="route">路径查询</button><button data-tab="audit">覆盖与版本</button></nav>
<div class="version" id="version"></div></header>
<div id="context"></div><main id="main"><noscript>请启用本地脚本，或打开 pages.csv 和 features.csv。</noscript></main>
<footer><a href="README.md">模型读取指南</a><a href="kb.json">结构化索引</a><a href="evidence.csv">证据表</a>
<a href="gaps.csv">补测清单</a><span id="stamp"></span></footer>
<script type="application/json" id="book">{raw}</script><script>{js}</script></body></html>"""
