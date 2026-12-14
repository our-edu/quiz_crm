<template>
	<div class="flex h-full flex-col relative">
		<div class="h-full pb-10" id="scrollContainer">
			<slot />
		</div>

		<div class="relative z-20">
			<div
				class="fixed bottom-0 left-0 w-full flex items-center justify-around border-t border-outline-gray-2 bg-surface-white standalone:pb-4 z-10"
			>
				<button
					v-for="tab in tabs"
					:key="tab.label"
					class="flex flex-col items-center justify-center py-3 transition active:scale-95"
					@click="handleClick(tab)"
				>
					<component
						:is="icons[tab.icon]"
						class="h-6 w-6 stroke-1.5"
						:class="[isActive(tab) ? 'text-ink-gray-9' : 'text-ink-gray-5']"
					/>
				</button>
			</div>
		</div>
	</div>
</template>
<script setup>
import { getSidebarLinks } from '@/utils'
import { useRouter } from 'vue-router'
import { computed, ref, watch } from 'vue'
import { sessionStore } from '@/stores/session'
import { usersStore } from '@/stores/user'
import * as icons from 'lucide-vue-next'

const { logout } = sessionStore()
const { userResource } = usersStore()
const router = useRouter()
const sidebarLinks = ref(getSidebarLinks())

watch(userResource, () => {
	sidebarLinks.value = getSidebarLinks()
})

const tabs = computed(() => [
	...sidebarLinks.value.flatMap((link) => link.items),
	{ label: 'Log out', icon: 'LogOut' },
])

const isActive = (tab) => tab.activeFor?.includes(router.currentRoute.value.name)

const handleClick = (tab) => {
	if (tab.label == 'Log out') logout.submit()
	else router.push({ name: tab.to })
}
</script>
