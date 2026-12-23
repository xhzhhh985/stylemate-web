// Per-view memory only. Call clear() on identity, wardrobe or preference changes.
export function stylingRequests<T>(usable: (value: T) => boolean, now = Date.now) {
  const entries = new Map<string, { result: Promise<T>; expires: number }>()
  function get(key: string, load: () => Promise<T>) {
    const hit = entries.get(key)
    if (hit && hit.expires > now()) return hit.result
    const entry = { result: load(), expires: Infinity }
    entries.set(key, entry)
    if (entries.size > 16) entries.delete(entries.keys().next().value!)
    function forget() {
      if (entries.get(key) === entry) entries.delete(key)
    }
    entry.result.then(value => {
      if (usable(value)) entry.expires = now() + 300_000
      else forget()
    }, forget)
    return entry.result
  }
  return { get, clear: () => entries.clear() }
}
