<?php
	require get_template_directory() . '/inc/theme.php';

	add_action('after_setup_theme', function () {
		add_theme_support('title-tag');
	});

	// ФИКС БАГА

	function acf_filter_rest_api_preload_paths( $preload_paths )
	{
		global $post;
		$rest_path   = rest_get_route_for_post( $post );
		$remove_path = add_query_arg( 'context', 'edit', $rest_path );
	
		return array_filter(
			$preload_paths,
			function( $url ) use ( $remove_path ) {
				return $url !== $remove_path;
			}
		);
	}

	add_filter( 'block_editor_rest_api_preload_paths', 'acf_filter_rest_api_preload_paths', 10, 1 );
	
	function acf_filter_rest_api_preload_paths2( $preload_paths )
	{
		global $post;
		$rest_path    = rest_get_route_for_post( $post );
		$remove_paths = array(
			add_query_arg( 'context', 'edit', $rest_path ),
			sprintf( '%s/autosaves?context=edit', $rest_path ),
		);
	
		return array_filter(
			$preload_paths,
			function( $url ) use ( $remove_paths ) {
				return ! in_array( $url, $remove_paths, true );
			}
		);
	}

	add_filter( 'block_editor_rest_api_preload_paths', 'acf_filter_rest_api_preload_paths2', 10, 1 );

	
	function filter_plugin_updates( $value ) {
		unset( $value->response['woo-variation-swatches/woo-variation-swatches.php'] );
		return $value;
	}
	
	add_filter( 'site_transient_update_plugins', 'filter_plugin_updates' );
	
	function theme_pagenavi() {
		global $wp_query;

		$args = array(
			'total'        => $wp_query->max_num_pages,
			'current'      => max( 1, get_query_var('paged') ),
			'prev_text' => 	'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
								<path d="M11.9999 -3.8147e-06L-3.8147e-06 12.0001L11.9999 24L15.4043 20.5957L8.99592 14.1873L24 14.1873V9.81267L8.99592 9.81267L15.4043 3.40433L11.9999 -3.8147e-06Z" fill="#42485A"/>
							</svg>',
			'next_text' => 	'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
								<path d="M12.0001 24L24 11.9999L12.0001 0L8.59573 3.40433L15.0041 9.81267H0V14.1873H15.0041L8.59573 20.5957L12.0001 24Z" fill="#42485A"/>
							</svg>',
			'type'      => 	'array',
			'end_size'  => 2,
			'mid_size'  => 2,
		);

		$pag = paginate_links( $args );

		if(isset($pag)) {
			if(get_query_var('paged') == 0) {
				array_unshift($pag, 
				'<span class="prev page-numbers">
					<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
						<path d="M11.9999 -3.8147e-06L-3.8147e-06 12.0001L11.9999 24L15.4043 20.5957L8.99592 14.1873L24 14.1873V9.81267L8.99592 9.81267L15.4043 3.40433L11.9999 -3.8147e-06Z" fill="#42485A"/>
					</svg>                
				</span>');
			}

			if($wp_query->max_num_pages == get_query_var('paged')) {
				array_push($pag, 
				'<span class="next page-numbers">
					<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
						<path d="M12.0001 24L24 11.9999L12.0001 0L8.59573 3.40433L15.0041 9.81267H0V14.1873H15.0041L8.59573 20.5957L12.0001 24Z" fill="#42485A"/>
					</svg>            
				</span>');
			}

			// удаляем добавку к пагинации для первой страницы
			$pag = preg_replace( '~/page/1/?([\'"])~', '', $pag );

			echo '<div class="navigation">' . implode("", $pag) . '</div>';
		}
	}