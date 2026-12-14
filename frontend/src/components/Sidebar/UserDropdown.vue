<template>
	<div class="p-2">
		<Dropdown :options="userDropdownOptions">
			<template v-slot="{ open }">
				<button
					class="flex h-12 py-2 items-center rounded-md duration-300 ease-in-out"
					:class="
						isCollapsed
							? 'px-0 w-auto'
							: open
							? 'bg-surface-white shadow-sm px-2 w-52'
							: 'hover:bg-surface-gray-3 px-2 w-52'
					"
				>
					<img
						v-if="branding.data?.banner_image"
						:src="branding.data?.banner_image.file_url"
						class="w-8 h-8 rounded flex-shrink-0"
					/>
					<LMSLogo v-else class="w-8 h-8 rounded flex-shrink-0" />
					<div
						class="flex flex-1 flex-col text-left duration-300 ease-in-out"
						:class="
							isCollapsed
								? 'opacity-0 ml-0 w-0 overflow-hidden'
								: 'opacity-100 ml-2 w-auto'
						"
					>
						<div class="text-base font-medium text-ink-gray-9 leading-none">
							<span
								v-if="
									branding.data?.app_name && branding.data?.app_name != 'Frappe'
								"
							>
								{{ branding.data?.app_name }}
							</span>
							<span v-else> {{ __('Evaluation') }} </span>
						</div>
						<div
							v-if="userResource.data"
							class="mt-1 text-sm text-ink-gray-7 leading-none"
						>
							{{ convertToTitleCase(userResource.data?.full_name) }}
						</div>
					</div>
					<div
						class="duration-300 ease-in-out"
						:class="
							isCollapsed
								? 'opacity-0 ml-0 w-0 overflow-hidden'
								: 'opacity-100 ml-2 w-auto'
						"
					>
						<ChevronDown class="h-4 w-4 text-ink-gray-7" />
					</div>
				</button>
			</template>
		</Dropdown>
	</div>
</template>

<script setup>
import { sessionStore } from '@/stores/session'
import { Dropdown } from 'frappe-ui'
import { convertToTitleCase } from '@/utils'
import { usersStore } from '@/stores/user'
import { markRaw, ref, onMounted, computed } from 'vue'
import Apps from '@/components/Sidebar/Apps.vue'
import LMSLogo from '@/components/Icons/LMSLogo.vue'
import { ChevronDown, LogOut, Moon, Sun } from 'lucide-vue-next'

const { logout, branding } = sessionStore()
const { userResource } = usersStore()
const theme = ref('light')

defineProps({
	isCollapsed: {
		type: Boolean,
		default: false,
	},
})

onMounted(() => {
	theme.value = localStorage.getItem('theme') || 'light'
	if (['light', 'dark'].includes(theme.value)) {
		document.documentElement.setAttribute('data-theme', theme.value)
	}
})

const toggleTheme = () => {
	const currentTheme = document.documentElement.getAttribute('data-theme')
	theme.value = currentTheme === 'dark' ? 'light' : 'dark'
	document.documentElement.setAttribute('data-theme', theme.value)
	localStorage.setItem('theme', theme.value)
}

const isSystemUser = () => {
	let cookies = new URLSearchParams(document.cookie.split('; ').join('&'))
	return cookies.get('system_user') === 'yes'
}

const userDropdownOptions = computed(() => [
	{
		group: '',
		items: [
			{
				icon: theme.value === 'light' ? Moon : Sun,
				label: 'Toggle Theme',
				onClick: toggleTheme,
			},
			{
				component: markRaw(Apps),
				condition: isSystemUser,
			},
			{
				icon: LogOut,
				label: 'Log out',
				onClick: () => logout.submit(),
			},
		],
	},
])
</script>
