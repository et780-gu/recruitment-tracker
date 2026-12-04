import {copyFile, mkdir, readFile, writeFile} from 'node:fs/promises';

const root = new URL('../', import.meta.url);
const sources = {html:'index.html', css:'style.css', script:'app.js', inventory:'jobs.json'};
const values = await Promise.all(Object.values(sources).map(path => readFile(new URL('src/' + path,root),'utf8')));
const declarations = Object.keys(sources).map((name,index) => {
  const value = values[index];
  return 'const ' + name + ' = ' + (name === 'inventory' ? JSON.stringify(JSON.parse(value)) : JSON.stringify(value)) + ';';
});
const worker = await readFile(new URL('src/worker.js',root),'utf8');
await mkdir(new URL('dist/server/',root),{recursive:true});
await mkdir(new URL('dist/.openai/',root),{recursive:true});
await writeFile(new URL('dist/server/index.js',root), declarations.join('\n') + '\n' + worker);
await copyFile(new URL('.openai/hosting.json',root),new URL('dist/.openai/hosting.json',root));
