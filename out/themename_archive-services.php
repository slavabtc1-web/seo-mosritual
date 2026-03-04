<?php get_header();

$terms = get_terms(
	array(
		'taxonomy' => 'cat-services',
		'parent' => 0,
	)
);

?>
	<div class="container">
		<?php
		if( !is_front_page() ) { ?>
			<div class="breadcrumbs" typeof="BreadcrumbList" vocab="https://schema.org/">
				<?php if(function_exists('bcn_display'))
					{
						bcn_display();
					}
				?>
			</div>
			<div class="title-page"><h1><?php the_archive_title(); ?></h1></div>
			<a style="margin-bottom:20px;" class="btn-main" href="/cemeteries/kladbishhe/">Купить место на кладбище</a>
		<?php } ?>

		<div class="archive-services">
			<div class="archive-services__body">
				<?php
					if(!empty($terms)) {
						if ( have_posts() ) {
							while ( have_posts() ) {
								the_post(); 
				
								if(!has_term( '', 'cat-services', $post )) {
									get_template_part( 'inc/theme/modules/service', 'item', array('item' => $post,) );
								}
							}
						}
						foreach($terms as $term) {
							get_template_part( 'inc/theme/modules/service-cat', 'item', array('item' => $term,) );
						}
					}
					else if(have_posts()) {
						while ( have_posts() ) {
							the_post(); 
			
							get_template_part( 'inc/theme/modules/service', 'item', array('item' => $post,) );
						}
					}
					else {
						echo 'Ничего не найдено';
					}
				?>
			</div>
		</div>
	</div>
<?php get_footer(); ?>