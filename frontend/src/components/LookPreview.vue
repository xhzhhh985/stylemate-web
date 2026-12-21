<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { Outfit } from '../outfitTypes'
import LookSpread from './LookSpread.vue'
import GarmentArt from './GarmentArt.vue'
import StyleIcon from './StyleIcon.vue'
defineProps<{ look: Outfit; saveLabel: string }>()
defineEmits<{ close: []; compare: []; save: [] }>()
const dialog = ref<HTMLDialogElement>()
onMounted(() => dialog.value?.showModal())
</script>
<template>
  <dialog
    ref="dialog"
    aria-labelledby="look-title"
    @click.self="dialog?.close()"
    @close="$emit('close')"
  >
    <section>
      <button aria-label="关闭" class="dismiss" @click="dialog?.close()">
        <StyleIcon name="close" />
      </button>
      <div class="canvas"><LookSpread :look="look" /></div>
      <div class="info">
        <div class="kicker">{{ look.scene }}　/　{{ look.season }}</div>
        <h2 id="look-title">{{ look.title }}</h2>
        <p>{{ look.description }}</p>
        <div class="parts">
          <figure v-for="item in look.garments" :key="item.id">
            <img v-if="item.imageUrl" :src="item.imageUrl" :alt="item.name" />
            <GarmentArt v-else :category="item.category" :color="item.tone" compact />
            <figcaption>
              {{ item.name }}<br /><small
                >{{ item.id === 0 ? '未购买 · ' : '' }}{{ item.color }}色 · {{ item.style }}</small
              >
            </figcaption>
          </figure>
        </div>
        <div class="options">
          <button class="primary-button" @click="$emit('save')">
            <StyleIcon name="save" />{{ saveLabel }}
          </button>
          <button class="outline-button" @click="$emit('compare')">
            <StyleIcon name="swap" />对比
          </button>
        </div>
      </div>
    </section>
  </dialog>
</template>
<style scoped>
dialog {
  width: min(940px, 92vw);
  margin: auto;
  padding: 0;
  border: 2px solid;
  max-height: 90dvh;
  background: var(--panel);
  color: inherit;
  box-shadow: 6px 6px var(--ink);
}
dialog::backdrop {
  background: #18140c80;
}
section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  position: relative;
}
.canvas {
  display: grid;
  align-content: center;
  background: #e7e6d7;
}
.canvas .spread {
  aspect-ratio: 1.08;
  height: auto;
}
.info {
  padding: 38px 26px 26px;
  min-width: 0;
  overflow-wrap: anywhere;
}
h2 {
  margin: 0;
  line-height: 1.3;
}
p,
small {
  color: var(--muted);
}
.parts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
figure {
  margin: 0;
  font-size: 12px;
}
figure img,
figure .garment-art.compact {
  display: block;
  width: 100%;
  height: 80px;
  object-fit: contain;
  background: var(--soft);
}
figcaption {
  margin-top: 5px;
  line-height: 1.5;
}
.options {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 20px;
}
.dismiss {
  position: absolute;
  right: 12px;
  top: 12px;
  background: var(--panel);
  display: grid;
  padding: 4px;
  z-index: 1;
}
@media (max-width: 700px) {
  section {
    display: block;
  }
  .canvas .spread {
    width: 100%;
    height: min(55vw, 230px);
  }
  .info {
    padding: 18px;
  }
  .options {
    margin-top: 12px;
    background: var(--panel);
    padding-block: 8px;
  }
}
</style>
