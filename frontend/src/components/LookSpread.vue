<script setup lang="ts">
import { computed } from 'vue'
import type { Garment, Outfit } from '../outfitTypes'
const props = defineProps<{ look: Outfit }>()
const pieces = computed(() => {
  const distinct = new Map<string, Garment>()
  for (const g of props.look.garments) if (!distinct.has(g.category)) distinct.set(g.category, g)
  return [...distinct.values()]
})
</script>
<template>
  <div class="spread" :class="{ 'photo-grid': !look.imageUrl && pieces.some(g => g.imageUrl?.startsWith('/inspiration/') || g.imageUrl?.startsWith('/src/localGoods/')) }">
    <img v-if="look.imageUrl" :src="look.imageUrl" :alt="look.title" loading="lazy" />
    <template v-else>
      <div v-for="g in pieces" :key="g.category" class="part" :class="'p' + g.category">
        <img v-if="g.imageUrl" :src="g.imageUrl" :alt="g.name" loading="lazy" />
        <svg v-else viewBox="0 0 160 184" :aria-label="g.name" role="img">
          <g :fill="g.tone" stroke="#22221f" stroke-width="1.7" stroke-linejoin="round">
            <g v-if="g.category === '外套'">
              <path d="M38 37L17 46 3 100 1 145l26 3 14-39M122 37l21 9 14 54 2 45-26 3-14-39" />
              <path d="M3 139l24 4-2 13-23-4zm154 0l-24 4 2 13 23-4z" />
              <path d="M34 42L66 27H94L126 42L120 78L129 153Q80 159 31 153L40 78Z" />
              <path
                fill="#0002"
                stroke="none"
                d="M38 57L47 85 40 145 73 155 31 153 40 80ZM125 56L112 99 117 151 129 153 120 78Z"
              />
              <path d="M77 41V155h6V41M37 146Q80 151 124 146" />
              <path d="M63 23L97 23 105 42 80 57 55 42Z" fill="#282822" />
              <path d="M62 21L80 52 54 42ZM98 21L80 52 106 42Z" />
              <path
                d="M44 62H70V87L57 91 44 87ZM90 62H116V87L103 91 90 87ZM44 63v6l13 4 13-4v-6zm46 0v6l13 4 13-4v-6zM60 104l-17 24 5 3 17-24zm40 0 17 24-5 3-17-24z"
              />
              <path
                d="M24 53L13 95 24 94M135 62l10 36-8 5M46 141h22M98 141h18"
                opacity=".45"
                fill="none"
              />
              <circle cx="80" cy="59" r="1.7" fill="#eee9ce" />
              <circle cx="80" cy="79" r="1.7" fill="#eee9ce" />
              <circle cx="80" cy="100" r="1.7" fill="#eee9ce" />
              <circle cx="80" cy="121" r="1.7" fill="#eee9ce" />
              <circle cx="80" cy="142" r="1.7" fill="#eee9ce" />
            </g>
            <g v-if="g.category === '上衣'">
              <path
                d="M61 27Q80 38 99 27L128 38 157 83 128 98 121 84 124 157Q80 161 36 157L39 84 32 98 3 83 32 38Z"
              />
              <path
                d="M60 27Q80 62 100 27M32 38L39 84M128 38L121 84M9 76L36 90M151 76L124 90M37 149Q80 153 123 149"
                fill="none"
              />
              <path d="M61 27Q80 50 99 27Q80 36 61 27" fill="#bcb5a7" />
              <path d="M40 82L53 145 37 157ZM121 84l-16 50 18 18" fill="#0001" stroke="none" />
              <path d="M40 66h80" stroke="#222" stroke-width="3" opacity=".76" />
              <path d="M40 78h80" stroke="#222" stroke-width="3" opacity=".76" />
              <path d="M40 90h80" stroke="#222" stroke-width="3" opacity=".76" />
              <path d="M40 102h80" stroke="#222" stroke-width="3" opacity=".76" />
              <path d="M40 114h80" stroke="#222" stroke-width="3" opacity=".76" />
              <path d="M40 126h80" stroke="#222" stroke-width="3" opacity=".76" />
              <path d="M40 138h80" stroke="#222" stroke-width="3" opacity=".76" />
            </g>
            <g v-if="g.category === '下装'">
              <path d="M43 9H117L123 50 134 172 87 176 80 66 73 176 26 172 37 50Z" />
              <path
                d="M42 20H118M43 20q-1 18-5 23 20-4 23-23M117 20q1 18 5 23-20-4-23-23M80 20v46M89 20v21q0 9-9 10M27 164L73 168M87 168l46-4M56 10v13h5V10m38 0v13h5V10"
                fill="none"
                stroke="#e8c29d"
                stroke-width="1.1"
              />
              <circle cx="80" cy="14" r="2" fill="#d1b085" />
              <path d="M78 59L59 171 73 174ZM82 55L110 172 87 175Z" fill="#0002" stroke="none" />
              <path d="M49 52L36 159M111 52l13 107" stroke="#fff" opacity=".32" stroke-width="2" />
            </g>
            <g v-if="g.category === '鞋子'">
              <g transform="translate(0 2) rotate(-14 80 70)">
                <path d="M17 44L47 49 61 38 98 64Q119 74 142 74Q156 76 154 96L14 91Z" />
                <path fill="#fff7e7" d="M14 80Q89 90 154 84v13Q60 99 14 91Z" />
                <path
                  d="M19 57l26 5-4 20M62 48l-7 9m16-3-7 9m16-3-7 9m16-3-7 9M104 83q5-11 16-12"
                />
                <path d="M48 64l18 8 33-4-35 12Z" fill="#cc4227" />
              </g>
              <g transform="translate(-5 49) rotate(4 80 70)">
                <path d="M17 44L47 49 61 38 98 64Q119 74 142 74Q156 76 154 96L14 91Z" />
                <path fill="#fff7e7" d="M14 80Q89 90 154 84v13Q60 99 14 91Z" />
                <path
                  d="M19 57l26 5-4 20M62 48l-7 9m16-3-7 9m16-3-7 9m16-3-7 9M104 83q5-11 16-12"
                />
                <path d="M48 64l18 8 33-4-35 12Z" fill="#cc4227" />
              </g>
            </g>
            <g v-if="g.category === '配饰'">
              <path d="M46 89Q42 18 80 18T114 89" stroke-width="8" fill="none" />
              <path d="M22 69L138 69 150 154 10 154Z" />
              <path d="M22 71L80 111 138 71M23 73L16 148H141L136 73" fill="none" />
              <rect x="69" y="98" width="22" height="16" rx="3" fill="#ebc890" />
              <path d="M75 105h10" />
            </g>
            <g v-if="g.category === '连衣裙'">
              <path d="M58 12q22 32 44 0l17 9-9 47 37 99q-67 20-134 0l37-99-9-47Z" />
              <path d="M50 67h60v9H50ZM55 77l-24 87m42-85-9 94m39-94 25 86" fill="none" />
              <path d="M42 22L14 63 34 75 47 51M118 22l28 41-20 12-13-24" />
            </g>
          </g>
        </svg>
      </div>
    </template>
  </div>
</template>
<style scoped>
.spread {
  height: 100%;
  width: 100%;
  position: relative;
  overflow: hidden;
}
.part {
  position: absolute;
  filter: drop-shadow(3px 5px 1.5px #1d1a162c);
}
.part > * {
  height: 100%;
  width: 100%;
  object-fit: contain;
}
.p上衣 {
  width: 42%;
  height: 63%;
  left: 25%;
  top: 4%;
  transform: rotate(9deg);
}
.p外套 {
  width: 56%;
  height: 78%;
  left: 0%;
  top: 9%;
  transform: rotate(-12deg);
}
.p下装 {
  width: 44%;
  height: 85%;
  right: 5%;
  top: 7%;
  transform: rotate(13deg);
}
.p配饰 {
  width: 27%;
  height: 38%;
  right: 0;
  bottom: 0;
  transform: rotate(8deg);
}
.p鞋子 {
  width: 33%;
  height: 46%;
  bottom: -6%;
  left: 23%;
  transform: rotate(-8deg);
}
.p连衣裙 {
  width: 58%;
  height: 90%;
  top: 3%;
  left: 14%;
  transform: rotate(-7deg);
}
.spread:not(:has(.p外套)) .p上衣 {
  left: 5%;
  width: 52%;
  height: 70%;
  transform: rotate(-9deg);
}

.spread > img {
  height: 100%;
  width: 100%;
  object-fit: contain;
}
.part:only-child {
  inset: 6%;
  width: 88%;
  height: 88%;
  transform: none;
}
.photo-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0,1fr));
  grid-auto-rows: minmax(0,1fr);
  gap: 4px;
  padding: 4px;
}
.photo-grid .part {
  position: static;
  width: 100%;
  height: 100%;
  min-height: 0;
  transform: none;
  filter: none;
  background: var(--panel);
}
.photo-grid .part:last-child:nth-child(odd) { grid-column: span 2; }
</style>
