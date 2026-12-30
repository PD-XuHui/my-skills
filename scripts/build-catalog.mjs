#!/usr/bin/env node
/**
 * 从每个 SKILL.md 生成 catalog.json（网站与检索的唯一数据源）。
 *
 * 用法：
 *   node scripts/build-catalog.mjs           生成 / 更新 catalog.json
 *   node scripts/build-catalog.mjs --check   只校验不写文件，有问题退出码 1
 *
 * 约定：
 *   - 分类目录 = 以两位数字开头的顶层目录（01-合规审核 …）
 *   - skill 目录 = 分类下的直接子目录，且含 SKILL.md
 *   - 以 _ 或 . 开头的目录跳过（_来源 等）
 *   - catalog.manual.json 里的人工条目按 name 覆盖自动提取的字段
 */

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'catalog.json');
const MANUAL = path.join(ROOT, 'catalog.manual.json');
const CHECK_ONLY = process.argv.includes('--check');

const CATEGORY_RE = /^\d{2}-/;

function readText(file) {
  return fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
}

/** 解析 YAML frontmatter 里的简单标量字段（本库只用 name / description） */
function parseFrontmatter(text) {
  if (!text.startsWith('---\n')) return { data: {}, body: text };
  const end = text.indexOf('\n---', 3);
  if (end === -1) return { data: {}, body: text };
  const raw = text.slice(4, end);
  const body = text.slice(end + 4).replace(/^\n/, '');
  const data = {};
  for (const line of raw.split('\n')) {
    const m = line.match(/^([A-Za-z_][\w-]*):\s*(.*)$/);
    if (!m) continue;
    let [, key, value] = m;
    value = value.trim();
    if (
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"))
    ) {
      value = value.slice(1, -1).replace(/\\"/g, '"');
    }
    data[key] = value;
  }
  return { data, body };
}

/** 按 ## 二级标题切段 */
function sections(body) {
  const map = new Map();
  const re = /^##\s+(.+)$/gm;
  const marks = [];
  let m;
  while ((m = re.exec(body))) marks.push({ title: m[1].trim(), start: m.index, contentStart: m.index + m[0].length });
  for (let i = 0; i < marks.length; i++) {
    const end = i + 1 < marks.length ? marks[i + 1].start : body.length;
    map.set(normalizeTitle(marks[i].title), body.slice(marks[i].contentStart, end).trim());
  }
  return map;
}

function normalizeTitle(t) {
  return t
    .replace(/[（(].*?[）)]/g, '')
    .replace(/\s+/g, '')
    .replace(/[：:]/g, '')
    .trim();
}

function findSection(map, candidates) {
  for (const key of candidates) {
    for (const [title, content] of map) {
      if (title.startsWith(key)) return content;
    }
  }
  return '';
}

/** 去掉 markdown 装饰，留下干净的中文句子 */
function clean(s) {
  return s
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/^\s*[-*+]\s+/, '')
    .replace(/^\s*\d+[.、)]\s+/, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function listItems(content, max = 4) {
  const items = [];
  for (const line of content.split('\n')) {
    if (!/^\s*(?:[-*+]|\d+[.、)])\s+/.test(line)) continue;
    const text = clean(line);
    if (text && text.length > 2) items.push(text);
    if (items.length >= max) break;
  }
  return items;
}

/** 段落（非列表、非表格、非代码、非加粗小标题） */
function paragraphs(content) {
  const out = [];
  let buf = [];
  let inFence = false;
  const flush = () => {
    if (buf.length) {
      const text = clean(buf.join(' '));
      if (text) out.push(text);
      buf = [];
    }
  };
  for (const line of content.split('\n')) {
    if (/^\s*```/.test(line)) { inFence = !inFence; flush(); continue; }
    if (inFence) continue;
    const t = line.trim();
    if (!t || t.startsWith('|') || /^[-*+]\s/.test(t) || /^\d+[.、)]\s/.test(t) || /^#{3,}\s/.test(t) || /^\*\*[^*]+\*\*:?$/.test(t)) {
      flush();
      continue;
    }
    buf.push(t);
  }
  flush();
  return out;
}

/** 从 "解决什么" 段里取「不做会怎样」的那句 */
function pickProblem(sectionContent, description) {
  const paras = paragraphs(sectionContent).filter(
    (p) => !/^(输入|输出|判定对象)\s*[:：]/.test(p) && !/^(输入|输出)\s/.test(p)
  );
  const priority = paras.find((p) => /不做|否则|不靠|不然|别再|不要再/.test(p));
  if (priority) return priority;
  const prose = paras.find((p) => p.length >= 12 && !/^\*\*/.test(p) && !/^[-—]/.test(p));
  if (prose) return prose;
  return '';
}

/** 从「输出」块或「输出格式」段取交付物 */
function pickOutputs(sectionContent, outputFormatContent) {
  const usable = (list) => list.filter((t) => t.length >= 6 && !/[:：]$/.test(t));

  const outIdx = sectionContent.search(/\*\*输出\*\*/);
  if (outIdx !== -1) {
    const block = sectionContent.slice(outIdx);

    // 优先取「**输出**」之后紧跟的列表项（最常见的写法）
    const items = usable(listItems(block, 3));
    if (items.length) return items;

    // 其次取行内写法「**输出**：一句话；另一句」
    const inlineOut = block.match(/\*\*输出\*\*[:：]\s*(.+)/);
    if (inlineOut) {
      const text = clean(inlineOut[1]);
      const parts = usable(text.split(/[；;，,]/).map((s) => s.replace(/[。.]$/, '').trim()));
      if (parts.length) return parts.slice(0, 3);
    }
  }

  const fromFormat = usable(listItems(outputFormatContent, 3));
  if (fromFormat.length) return fromFormat;

  // 兜底：把「输出格式」的代码块第一行当交付物
  const fence = outputFormatContent.match(/```[a-z]*\n([^\n]+)/);
  if (fence) {
    const line = clean(fence[1]);
    if (line.length >= 6) return [line];
  }
  return [];
}

function listSkills() {
  const entries = fs.readdirSync(ROOT, { withFileTypes: true });
  const categories = entries
    .filter((e) => e.isDirectory() && CATEGORY_RE.test(e.name))
    .map((e) => e.name)
    .sort();

  const skills = [];
  for (const category of categories) {
    const catDir = path.join(ROOT, category);
    for (const dir of fs.readdirSync(catDir, { withFileTypes: true })) {
      if (!dir.isDirectory()) continue;
      const skillDir = path.join(catDir, dir.name);
      const skillFile = path.join(skillDir, 'SKILL.md');
      if (!fs.existsSync(skillFile)) continue;

      const text = readText(skillFile);
      const { data, body } = parseFrontmatter(text);
      const name = data.name || dir.name;
      const description = data.description || '';
      const map = sections(body);

      const whenToUse = findSection(map, ['什么时候用', '何时使用', '适用场景']);
      const whatItSolves = findSection(map, ['这个skill解决什么', '解决哪个工作流', '解决什么']);
      const outputFormat = findSection(map, ['输出格式', '输出']);

      const scenario = listItems(whenToUse, 3).map((s) => s.replace(/[。.]$/, ''));
      const problem = pickProblem(whatItSolves, description);
      const outputs = pickOutputs(whatItSolves, outputFormat);

      skills.push({
        name,
        category,
        path: `${category}/${dir.name}`,
        description,
        scenario,
        problem,
        outputs,
        hasScripts: fs.existsSync(path.join(skillDir, 'scripts')) &&
          fs.readdirSync(path.join(skillDir, 'scripts')).length > 0,
        hasReferences: fs.existsSync(path.join(skillDir, 'references')),
        updated: fs.statSync(skillFile).mtime.toISOString().slice(0, 10),
      });
    }
  }
  return { categories, skills };
}

function main() {
  const { categories, skills } = listSkills();

  let manual = {};
  if (fs.existsSync(MANUAL)) {
    try {
      manual = JSON.parse(readText(MANUAL));
    } catch (err) {
      console.error(`catalog.manual.json 解析失败：${err.message}`);
      process.exit(1);
    }
  }

  const problems = [];
  const merged = skills.map((s) => {
    const override = manual[s.name] || {};
    const item = { ...s, ...override };
    if (!item.description) problems.push(`${s.name}: 缺 description`);
    if (!item.scenario.length) problems.push(`${s.name}: 缺「什么时候用」`);
    if (!item.problem) problems.push(`${s.name}: 缺「不做会怎样」`);
    if (!item.outputs.length) problems.push(`${s.name}: 缺「交付物」`);
    return item;
  });

  const names = merged.map((s) => s.name);
  const dup = names.filter((n, i) => names.indexOf(n) !== i);
  if (dup.length) problems.push(`重复 name：${[...new Set(dup)].join(', ')}`);

  const byCategory = categories.map((c) => ({
    id: c,
    name: c.replace(/^\d{2}-/, ''),
    count: merged.filter((s) => s.category === c).length,
  }));

  const catalog = {
    schema: 1,
    generatedAt: new Date().toISOString(),
    repo: 'PD-XuHui/my-skills',
    stats: {
      categories: byCategory.length,
      skills: merged.length,
      withScripts: merged.filter((s) => s.hasScripts).length,
    },
    categories: byCategory,
    skills: merged,
  };

  if (probblemsAreFatal(problems)) {
    console.error('发现以下问题：');
    for (const p of problems) console.error('  - ' + p);
    if (CHECK_ONLY) process.exit(1);
  } else if (problems.length) {
    console.warn('提醒（不阻断）：');
    for (const p of problems) console.warn('  - ' + p);
  }

  if (CHECK_ONLY) {
    console.log(`校验通过：${byCategory.length} 个分类 / ${merged.length} 个 skill`);
    return;
  }

  fs.writeFileSync(OUT, JSON.stringify(catalog, null, 2) + '\n', 'utf8');
  console.log(`已写入 catalog.json：${byCategory.length} 个分类 / ${merged.length} 个 skill`);
  for (const c of byCategory) console.log(`  ${c.id}  ${c.count} 个`);
}

function probblemsAreFatal(problems) {
  return problems.some((p) => p.startsWith('重复 name') || p.includes('解析失败'));
}

main();
