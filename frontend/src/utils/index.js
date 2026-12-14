import { useTimeAgo } from '@vueuse/core'
import { usersStore } from '@/stores/user'
import DOMPurify from 'dompurify'

export function timeAgo(date) {
	return useTimeAgo(date).value
}

export function convertToTitleCase(str) {
	if (!str) {
		return ''
	}

	return str
		.toLowerCase()
		.split(' ')
		.map(function (word) {
			return word.charAt(0).toUpperCase().concat(word.substr(1))
		})
		.join(' ')
}
export const sanitizeHTML = (text) => {
	text = DOMPurify.sanitize(decodeEntities(text), {
		ALLOWED_TAGS: [
			'b',
			'br',
			'h1',
			'h2',
			'h3',
			'h4',
			'h5',
			'h6',
			'table',
			'thead',
			'tbody',
			'tr',
			'th',
			'td',
			'i',
			'em',
			'strong',
			'a',
			'p',
			'br',
			'ul',
			'ol',
			'li',
			'img',
			'blockquote',
		],
		ALLOWED_ATTR: ['href', 'target', 'src'],
	})
	return text
}

export const decodeEntities = (encodedString) => {
	const textarea = document.createElement('textarea')
	textarea.innerHTML = encodedString
	return textarea.value
}

export function getSidebarLinks() {
	let links = getSidebarItems()

	links.forEach((link) => {
		link.items = link.items.filter((item) => {
			return item.condition ? item.condition() : true
		})
	})

	links = links.filter((link) => {
		return link.items.length > 0
	})

	return links
}

const getSidebarItems = () => {
	return [
		{
			label: 'Quizzes',
			hideLabel: true,
			items: [
				{
					label: 'Quizzes',
					icon: 'CircleHelp',
					to: 'Quizzes',
					condition: () => {
						return isAdmin()
					},
					activeFor: [
						'Quizzes',
						'QuizForm',
						'QuizPage',
						'QuizSubmissionList',
						'QuizSubmission',
					],
				},
			],
		},
	]
}

// Quiz pages are for staff who build or review evaluation templates.
const isAdmin = () => {
	const { userResource } = usersStore()
	const user = userResource?.data
	return (
		user?.is_instructor ||
		user?.is_moderator ||
		user?.is_evaluator ||
		user?.is_marketing
	)
}
