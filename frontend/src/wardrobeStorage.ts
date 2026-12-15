import { addNewDemoItems, demoItems, removeUnchangedDemoItems, type DemoGarment } from './demoData.ts'

type StorageAccess = Pick<Storage, 'getItem' | 'setItem'>

export function wardrobeKey(scope: string): string {
  return scope === 'guest' ? 'stylemate-demo-wardrobe-v1' : `stylemate-demo-wardrobe-v1:${scope}`
}

function demoSeedKey(scope: string): string { return `stylemate-demo-seed-v2:${scope}` }
function accountCleanupKey(scope: string): string { return `stylemate-account-clean-v3:${scope}` }

export function loadWardrobe(scope: string, storage: StorageAccess): DemoGarment[] {
  const saved = storage.getItem(wardrobeKey(scope))
  if (scope !== 'guest') {
    if (!saved) return []
    const existing = JSON.parse(saved) as DemoGarment[]
    if (!Array.isArray(existing)) return []
    if (storage.getItem(accountCleanupKey(scope))) return existing
    const cleaned = removeUnchangedDemoItems(existing, demoItems)
    storage.setItem(wardrobeKey(scope), JSON.stringify(cleaned))
    storage.setItem(accountCleanupKey(scope), '1')
    return cleaned
  }
  if (!saved) {
    storage.setItem(demoSeedKey(scope), '1')
    return demoItems
  }
  const existing = JSON.parse(saved) as DemoGarment[]
  if (!Array.isArray(existing)) return demoItems
  if (storage.getItem(demoSeedKey(scope))) return existing
  const merged = addNewDemoItems(existing, demoItems)
  storage.setItem(wardrobeKey(scope), JSON.stringify(merged))
  storage.setItem(demoSeedKey(scope), '1')
  return merged
}

export function outfitsKey(scope: string): string {
  return scope === 'guest' ? 'stylemate-demo-outfits-v1' : `stylemate-demo-outfits-v1:${scope}`
}

export function legacyData(userId: number, storage: Pick<Storage, 'getItem'>) {
  const scope = `user-${userId}`
  const marker = `stylemate-imported-v1:${scope}`
  if (storage.getItem(marker)) return null
  const garments = JSON.parse(storage.getItem(wardrobeKey(scope)) ?? '[]') as DemoGarment[]
  const outfits = JSON.parse(storage.getItem(outfitsKey(scope)) ?? '[]') as unknown[]
  if (!Array.isArray(garments) || !Array.isArray(outfits)) throw new Error('旧数据格式错误')
  const personal = removeUnchangedDemoItems(garments, demoItems)
  return personal.length || outfits.length ? { marker, garments: personal, outfits } : null
}
