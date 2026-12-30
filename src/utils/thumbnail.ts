const INVALID_TOKENS = new Set(['none', 'null', 'undefined']);
const SKIP_BODY_IMAGE_PATTERNS = ['sticker', 'ogq_', 'storep-phinf', 'profile'];

export function normalizeThumbnailUrl(raw?: string): string {
	const value = (raw || '').trim();
	if (!value || INVALID_TOKENS.has(value.toLowerCase())) {
		return '';
	}
	if (!value.startsWith('http://') && !value.startsWith('https://') && !value.startsWith('/')) {
		return '';
	}

	if (value.includes('blogthumb.pstatic.net')) {
		const replacedHost = value.replace('blogthumb.pstatic.net', 'mblogthumb-phinf.pstatic.net');
		if (/[?&]type=[^&]*/.test(replacedHost)) {
			return replacedHost.replace(/([?&])type=[^&]*/, '$1type=w800');
		}
		return `${replacedHost}${replacedHost.includes('?') ? '&' : '?'}type=w800`;
	}

	if (value.includes('mblogthumb-phinf.pstatic.net') && !value.includes('?')) {
		return `${value}?type=w800`;
	}

	return value;
}

export function extractFirstBodyImage(body?: string): string {
	if (!body) {
		return '';
	}

	const pattern = /<img[^>]+src=["']([^"']+)["']|!\[[^\]]*\]\((https?:\/\/[^)\s]+)\)/gi;
	let match: RegExpExecArray | null;
	while ((match = pattern.exec(body)) !== null) {
		const candidate = (match[1] || match[2] || '').trim();
		if (!candidate) {
			continue;
		}
		const lower = candidate.toLowerCase();
		if (SKIP_BODY_IMAGE_PATTERNS.some((token) => lower.includes(token))) {
			continue;
		}
		const normalized = normalizeThumbnailUrl(candidate);
		if (normalized) {
			return normalized;
		}
	}

	return '';
}

export function resolvePostThumbnails(
	thumbnail?: string,
	body?: string
): { primary: string; fallback: string } {
	const normThumb = normalizeThumbnailUrl(thumbnail);
	const bodyImg = extractFirstBodyImage(body);

	if (normThumb) {
		return {
			primary: normThumb,
			fallback: bodyImg && bodyImg !== normThumb ? bodyImg : '',
		};
	}

	return {
		primary: bodyImg,
		fallback: '',
	};
}
