#!/usr/bin/env bash
#
# Apply the feed patches kept under patches/feeds/.
#
# Based on upstream scripts/apply-feed-patches.sh with one difference: the
# feeds are unpinned HEAD, so an upstream feed may move on and leave a patch
# stale. Instead of aborting the whole build, try GNU patch with fuzz (-F3);
# if that still does not apply, emit a GitHub warning and skip that one patch.
# The feed-present check is unchanged.

set -Eeuo pipefail

cd "$(cd "$(dirname "$0")" && pwd)/.." || exit 1

if [[ ! -d patches/feeds ]]; then
	echo "No patches/feeds directory, nothing to apply."
	exit 0
fi

configured_feeds="$(perl ./scripts/feeds list -n)"

applied=0
fuzzed=0
stale=0
skipped=0
absent=0
disabled=0

while IFS= read -r -d '' patch_file; do
	feed_path="${patch_file#patches/feeds/}"
	feed_name="${feed_path%%/*}"
	if ! grep -Fxq -- "$feed_name" <<< "$configured_feeds"; then
		disabled=$((disabled + 1))
		continue
	fi

	feed_dir="feeds/$feed_name"

	if [[ ! -d "$feed_dir" ]]; then
		echo "Feed patch skipped, feed '$feed_name' is not present: $patch_file" >&2
		echo "  -> run './scripts/feeds update -a && ./scripts/feeds install -a' first" >&2
		if [[ "${FEED_PATCHES_STRICT:-0}" == "1" ]]; then
			exit 1
		fi
		absent=$((absent + 1))
		continue
	fi

	if git -C "$feed_dir" apply --check < "$patch_file" 2>/dev/null; then
		echo "Applying feed patch: $patch_file"
		git -C "$feed_dir" apply < "$patch_file"
		applied=$((applied + 1))
	elif git -C "$feed_dir" apply --reverse --check < "$patch_file" 2>/dev/null; then
		echo "Feed patch already applied: $patch_file"
		skipped=$((skipped + 1))
	elif patch -p1 -d "$feed_dir" -F3 --forward --batch --no-backup-if-mismatch --dry-run \
		< "$patch_file" >/dev/null 2>&1; then
		echo "Applying feed patch with fuzz: $patch_file"
		patch -p1 -d "$feed_dir" -F3 --forward --batch --no-backup-if-mismatch \
			< "$patch_file" >/dev/null
		fuzzed=$((fuzzed + 1))
	else
		echo "::warning::Feed patch does not apply cleanly, skipped: $patch_file" >&2
		stale=$((stale + 1))
	fi
done < <(find patches/feeds -type f -name '*.patch' -print0 | sort -z)

echo "Feed patches: $applied applied, $fuzzed applied with fuzz, $skipped already present, $stale stale skipped, $absent skipped (feed absent), $disabled skipped (feed disabled)."
