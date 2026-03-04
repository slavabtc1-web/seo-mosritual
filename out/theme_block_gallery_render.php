<?php
$classes = isset($block['className']) ? $block['className'] : '';
$align = (isset($block['align']) && !empty($block['align'])) ? 'align' . $block['align'] : '';

$gallery = get_field('gallery');

if(!empty($gallery)) {
?>
	<div class="block-gallery <?= $classes; ?> <?= $align; ?>">
		<div class="block-gallery__body">
			<?php foreach($gallery as $image) { ?>
				<div class="block-gallery__image" data-fancybox data-src="<?php echo wp_get_attachment_image_url($image, 'full') ?>">
					<?php echo wp_get_attachment_image($image, 'full') ?>
				</div>
			<?php } ?>
		</div>
	</div>
<?php } ?>