<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { wardrobeRequest } from '../wardrobeApi'
import type { Garment } from '../outfitTypes'
import ClosetBrowser from './ClosetBrowser.vue'
import GarmentArt from './GarmentArt.vue'

type Draft = {
  id: number
  version: number
  title: string
  productId: number
  purchased: boolean
  linkedId?: number
  product: Garment
  items: Garment[]
}
const props = defineProps<{ uid: number; items: Garment[] }>()
const emit = defineEmits<{ changed: []; count:[n:number] }>()
const rows = ref<Draft[]>([])
const busy = ref(false)
const notice = ref('')
const editing = ref<number>()
const title = ref('')
const ids = ref<number[]>([])
const chosen = ref<number[]>([])
const links = ref<Record<number, number>>({})
const groups = computed(() => {
  const result = new Map<number, Draft[]>()
  for (const row of rows.value)
    result.set(row.productId, [...(result.get(row.productId) ?? []), row])
  return [...result.values()].map((looks) => ({ first: looks[0]!, looks }))
})
async function act(action?: () => Promise<string>) {
  if (busy.value) return
  busy.value = true
  notice.value = ''
  try {
    if (action) notice.value = await action()
    rows.value = await wardrobeRequest(props.uid, 'try-on/drafts')
    emit('count',rows.value.length)
    editing.value = undefined
    chosen.value = []
  } catch (e) {
    notice.value = (e as Error).message
  } finally {
    busy.value = false
  }
}
onMounted(() => act())
function edit(row: Draft) {
  editing.value = row.id
  title.value = row.title
  ids.value = row.items.filter((i) => i.id > 0).map((i) => i.id)
}
function toggle(id: number) {
  ids.value = ids.value.includes(id) ? ids.value.filter((i) => i !== id) : [...ids.value, id]
}
function update(row: Draft) {
  void act(async () => {
    await wardrobeRequest(props.uid, 'try-on/drafts/' + row.id, 'PUT', {
      title: title.value,
      itemIds: ids.value,
      version: row.version,
    })
    return '草稿已更新'
  })
}
function remove(row: Draft) {
  if (!confirm('删除草稿「' + row.title + '」？')) return
  void act(async () => {
    await wardrobeRequest(
      props.uid,
      'try-on/drafts/' + row.id + '?version=' + row.version,
      'DELETE',
    )
    return '草稿已删除'
  })
}
let previous = '',
  requestKey = ''
function purchase(row: Draft, looks: Draft[]) {
  const selected = looks.filter((d) => chosen.value.includes(d.id))
  const action = row.purchased ? '复用已购单品' : '将商品加入衣橱'
  if (!confirm(action + '，转为正式穿搭 ' + selected.length + ' 套，其他草稿保留。确认继续？'))
    return
  const body = {
    drafts: Object.fromEntries(selected.map((d) => [d.id, d.version])),
    linkId: links.value[row.productId],
  }
  const signature = row.productId + JSON.stringify(body)
  if (signature !== previous) {
    previous = signature
    requestKey = crypto.randomUUID()
  }
  void act(async () => {
    await wardrobeRequest(props.uid, 'try-on/products/' + row.productId + '/purchase', 'POST', {
      ...body,
      requestKey,
    })
    emit('changed')
    return '已确认购买，新增 ' + selected.length + ' 套私人穿搭。'
  })
}
</script>
<template>
  <section class="trial-shelf">
    <strong>私人试搭草稿 · {{ rows.length }} <small>仅自己可见</small></strong>
    <p role="status">{{ busy ? '正在同步…' : notice }}</p>
    <button v-if="notice" class="text-button" @click="act()">刷新草稿</button>
    <p v-if="!rows.length && !busy">在智能搭配中选择商品图片，试搭后可在这里回看。</p>
    <section v-for="{ first, looks } of groups" :key="first.productId" :inert="busy">
      <header>
        <img :src="first.product.imageUrl" :alt="first.product.name" loading="lazy" />
        <div>
          <small
            >{{ first.purchased ? '已购买' : '未购买' }} · {{ first.product.season }} ·
            {{ first.product.style }}</small
          >
          <h3>{{ first.product.name }}</h3>
          勾选要转为正式穿搭的草稿
        </div>
      </header>
      <article v-for="row in looks" :key="row.id">
        <label><input v-model="chosen" type="checkbox" :value="row.id" /> {{ row.title }}</label>
        <div class="pieces">
          <figure v-for="item in row.items" :key="item.id">
            <img v-if="item.imageUrl" :src="item.imageUrl" :alt="item.name" loading="lazy" />
            <GarmentArt v-else :category="item.category" :color="item.tone" compact />
            <figcaption>{{ item.name }}{{ item.id < 0 ? '（已删除，请替换）' : '' }}</figcaption>
          </figure>
        </div>
        <button class="text-button" @click="edit(row)">编辑草稿</button>
        <button class="text-button" @click="remove(row)">删除</button>
        <div v-if="editing === row.id">
          <label>标题<input v-model="title" maxlength="50" /></label>
          <p>选择搭配单品 · {{ ids.length }} 件，保存时更新单品快照</p>
          <ClosetBrowser
            :items="items.filter((i) => i.category !== first.product.category)"
            :selected="ids"
            @choose="toggle($event.id)"
          />
          <button class="outline-button" @click="editing = undefined">取消</button>
          <button
            class="primary-button"
            :disabled="!ids.length || !title.trim()"
            @click="update(row)"
          >
            保存修改
          </button>
        </div>
      </article>
      <label v-if="first.purchased && !first.linkedId"
        >原衣物已删除，请重新关联
        <select v-model="links[first.productId]">
          <option
            v-for="i in items.filter((i) => i.category === first.product.category)"
            :key="i.id"
            :value="i.id"
          >
            {{ i.name }}
          </option>
        </select>
      </label>
      <button
        class="primary-button"
        :disabled="!!editing || (first.purchased && !looks.some((d) => chosen.includes(d.id)))"
        @click="purchase(first, looks)"
      >
        {{ first.purchased ? '转换选中草稿' : '确认购买并入柜' }} ·
        {{ looks.filter((d) => chosen.includes(d.id)).length }} 套
      </button>
    </section>
  </section>
</template>
<style scoped>
.trial-shelf {
  border: 2px solid currentColor;
  background: #fcf9f3;
  margin: 0 0 24px;
  padding: 16px;
  overflow-wrap: anywhere;
}
summary,
label {
  font-weight: bold;
  cursor: pointer;
}
small {
  font-weight: normal;
  margin-inline: 8px;
}
header,
.pieces {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
header img,
figure img,
figure :deep(svg) {
  width: 84px;
  height: 92px;
  object-fit: contain;
  background: #eee9df;
}
figure {
  margin: 12px 0;
  width: 90px;
  font-size: 12px;
}
section,
article {
  padding: 16px 0;
  border-top: 1px solid #bbb;
}
button {
  margin: 6px 12px 6px 0;
}
input[type='checkbox'] {
  width: 18px;
  height: 18px;
  accent-color: #da381b;
  vertical-align: middle;
}
</style>
