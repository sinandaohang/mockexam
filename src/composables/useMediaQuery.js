import { onBeforeUnmount, onMounted, ref } from "vue";

export function useMediaQuery(query) {
  const mq = window.matchMedia(query);
  const matches = ref(mq.matches);
  const handler = (e) => (matches.value = e.matches);

  onMounted(() => mq.addEventListener("change", handler));
  onBeforeUnmount(() => mq.removeEventListener("change", handler));

  return matches;
}
