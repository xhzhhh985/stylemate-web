// Run from frontend. The local preview uses the same catalog and filters as Vue.
import { build } from 'vite'
import { readFile, writeFile, mkdir } from 'node:fs/promises'

const result = await build({
  configFile: false,
  build: {
    write: false,
    lib: { entry: 'scripts/album-data.ts', name: 'albumData', formats: ['iife'] },
  },
})
const output = Array.isArray(result) ? result[0] : result
const template = await readFile('scripts/album.html', 'utf8')
const code = output.output[0].code
const exportsLine = 'const { photoItems, photoLooks, rankLooks, seasonNow, readTaste, channels, inChannel, searchInspiration, defaults } = albumData'
await mkdir('../.local-run', {recursive:true})
await writeFile('../.local-run/StyleMate-52.html', template.replace('/*bundle*/', () => [code,exportsLine].join('\n')))
