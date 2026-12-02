import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { parse } from 'csv-parse/sync';

export const dataDir = resolve(process.env.DATA_DIR ?? resolve(process.cwd(), '..', 'data'));
export async function readCsv<T extends Record<string,string>>(file:string):Promise<T[]> { const text=await readFile(resolve(dataDir,file),'utf8'); return parse(text,{columns:true,skip_empty_lines:true,trim:true}) as T[] }
