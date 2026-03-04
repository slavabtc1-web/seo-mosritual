<?php 
	// =========== REGISTRATION BLOCK ===============
	add_filter('block_categories_all', 'add_blocks_category', 10 );

	function add_blocks_category($categories)
	{
		$categories[] = array(
			'slug'  => 'theme-blocks',
			'title' => 'Блоки темы',
			'icon'  => null,
		);
		return $categories;
	}

	function add_blocks()
	{
		$ignore = array('.','..');
		$bpath = __DIR__.'/theme/blocks/';
		$blocks = scandir($bpath);

		foreach ($blocks as $folder)
		{
			if(!in_array($folder, $ignore))
			{
				if(file_exists($bpath.$folder.'/index.php'))
				{
					// $this->blocks[$folder] = require_once $bpath.$folder.'/index.php';
					require_once $bpath.$folder.'/index.php';
				}
			}
		}
	}
	add_blocks();

	// =========== GUTENBERG ===============

	add_action( 'after_setup_theme', 'gutenber_add_setup' );

	function gutenber_add_setup()
	{
		add_theme_support( 'align-wide' );
	}

	// ============== ADD THEME PAGE ===============

	if (function_exists('acf_add_options_page'))
	{
		acf_add_options_page(array(
			'page_title'        => 'Параметры темы',
			'menu_title'        => 'Параметры темы',
			'menu_slug'         => 'gs-theme-params',
			'capability'        => 'manage_options',
			'parent_slug'       => 'themes.php',
			'icon_url'          => 'dashicons-location-alt',
			'redirect'          => false,
			'autoload'          => true,
			'update_button'     => 'Обновить',
			'updated_message'   => 'Параметры темы обновлены',
		));
	}

	// ============== GENERATE-LINKS ===============

	add_action('sanitize_title', 'url_translit_iso', 0);

	$iso_my_thm = array(
		"Є"=>"EH","є"=>"eh","І"=>"I","і"=>"i","Ї"=>"i","ї"=>"i",
		"А"=>"A","Б"=>"B","В"=>"V","Г"=>"G","Д"=>"D",
		"Е"=>"E","Ё"=>"JO","Ж"=>"ZH",
		"З"=>"Z","И"=>"I","Й"=>"JJ","К"=>"K","Л"=>"L",
		"М"=>"M","Н"=>"N","О"=>"O","П"=>"P","Р"=>"R",
		"С"=>"S","Т"=>"T","У"=>"U","Ф"=>"F","Х"=>"KH",
		"Ц"=>"C","Ч"=>"CH","Ш"=>"SH","Щ"=>"SHH","Ъ"=>"'",
		"Ы"=>"Y","Ь"=>"","Э"=>"EH","Ю"=>"YU","Я"=>"YA",
		"а"=>"a","б"=>"b","в"=>"v","г"=>"g","д"=>"d",
		"е"=>"e","ё"=>"jo","ж"=>"zh",
		"з"=>"z","и"=>"i","й"=>"jj","к"=>"k","л"=>"l",
		"м"=>"m","н"=>"n","о"=>"o","п"=>"p","р"=>"r",
		"с"=>"s","т"=>"t","у"=>"u","ф"=>"f","х"=>"kh",
		"ц"=>"c","ч"=>"ch","ш"=>"sh","щ"=>"shh","ъ"=>"",
		"ы"=>"y","ь"=>"","э"=>"eh","ю"=>"yu","я"=>"ya",
		"—"=>"-","«"=>"","»"=>"","…"=>"","№"=>"#"
	);

	function url_translit_iso($title)
	{
		global $iso_my_thm;
		if (!is_array($iso_my_thm)) {
			$iso_my_thm = array();
		}
		return strtr($title, $iso_my_thm);
	}
	
	// ============== ADD SCRIPTS ===============

	add_action( 'wp_enqueue_scripts', 'theme_name_scripts' );

	function theme_name_scripts()
	{
		wp_enqueue_style( 'style', get_template_directory_uri() . '/assets/css/style.css', array(), '1.0.0', false );
		wp_enqueue_style( 'slider', get_template_directory_uri() . '/assets/css/swiper-bundle.min.css', array(), '1.0.0', false );
		wp_enqueue_style( 'fancybox', get_template_directory_uri() . '/assets/css/fancybox.css', array(), '1.0.0', false );
		wp_enqueue_style( 'nouislider', get_template_directory_uri() . '/assets/css/nouislider.css', array(), '1.0.0', false );
		wp_enqueue_style( 'select2', get_template_directory_uri() . '/assets/css/select2.min.css', array(), '1.0.0', false );
		
		wp_enqueue_script( 'jquery' );
		wp_enqueue_script( 'maskedinput', get_template_directory_uri() . '/assets/js/maskedinput.min.js', array(), '1.0.0', true );
		wp_enqueue_script( 'slider', get_template_directory_uri() . '/assets/js/swiper-bundle.min.js', array(), '1.0.0', true );
		wp_enqueue_script( 'fancybox', get_template_directory_uri() . '/assets/js/fancybox.js', array('jquery'), '1.0.0', true );
		wp_enqueue_script( 'modal-window', get_template_directory_uri() . '/assets/js/modal-window.js', array('jquery'), '1.0.0', true );
		wp_enqueue_script( 'script', get_template_directory_uri() . '/assets/js/script.js', array('jquery'), '1.0.0', true );
		wp_enqueue_script( 'script-jquery', get_template_directory_uri() . '/assets/js/script-jquery.js', array('jquery'), '1.0.0', true );
		wp_enqueue_script( 'dynamicAdapt', get_template_directory_uri() . '/assets/js/dynamicAdapt.js', array(), '1.0.0', true );
		wp_enqueue_script( 'woocommerceNotices', get_template_directory_uri() . '/assets/js/woocommerceNotices.js', array(), '1.0.0', true );
		wp_enqueue_script( 'select2', get_template_directory_uri() . '/assets/js/select2.min.js', array(), '1.0.0', true );
		wp_enqueue_script( 'nouislider', get_template_directory_uri() . '/assets/js/nouislider.js', array(), '1.0.0', true );
	}

	// ============== REGISTER-MENU ===============
	
	register_nav_menus(array(
		'header-menu' => 'Меню верхнее',

		'footer-services' => 'Меню услуги',
		'footer-products' => 'Меню ритуальные товары',
		'footer-info' => 'Меню информация',
		'footer-menu' => 'Меню нижнее',
	));

	// ============== THEME-SUPPORTS ===============

	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'custom-logo' );
	// add_theme_support('title-tag');
	add_theme_support( 'woocommerce' );

	// ============== CUSTOMIZE-PAGINATION ===============

	add_filter('navigation_markup_template', 'my_navigation_template', 10, 2 );  // удаляет H2 из шаблона пагинации    

	function my_navigation_template( $template, $class )
	{
		return '
		<nav class="navigation %1$s" role="navigation">
			<div class="nav-links">%3$s</div>
		</nav>    
		';
	}

	function show_post($path) {
		$post = get_page_by_path($path);
		$content = apply_filters('the_content', $post->post_content);
		echo $content;
	}

	// ============== CONTACT-FORM-7 FILTERS ===============

	add_filter( 'get_the_archive_title', function( $title )
	{
		return preg_replace('~^[^:]+: ~', '', $title );
	});

	add_filter('wpcf7_form_elements', function($content)
	{
		$content = preg_replace('/<(span).*?class="\s*(?:.*\s)?wpcf7-form-control-wrap(?:\s[^"]+)?\s*"[^\>]*>(.*)<\/\1>/i', '\2', $content);
		return $content;
	});

	// ============== ADD-WOOCOMMERCE ===============

	require get_template_directory() . '/inc/woocommerce/hooks.php';

	// ============== ARCHIVE-POSTS-PER-PAGE ===============

	add_action( 'pre_get_posts', 'services_per_page' );

	function services_per_page( $services ){
		if( !is_admin() && $services->is_main_query() && $services->is_post_type_archive('services') || !is_admin() && $services->is_main_query() && is_tax('cat-services')){
			$services->set( 'posts_per_page', -1 );
			$services->set( 'posts_per_archive_page', -1 );
		}
	}
	
	add_action( 'pre_get_posts', 'reviews_per_page' );

	function reviews_per_page( $reviews ){
		if( !is_admin() && $reviews->is_main_query() && $reviews->is_post_type_archive('reviews')){
			$reviews->set( 'posts_per_page', 10 );
			$reviews->set( 'posts_per_archive_page', 10 );
		}
	}
	
	// ============== TRANSLATE ===============

	add_filter('gettext', 'translate_text');
	add_filter('ngettext', 'translate_text');

	function translate_text($translated) {
		$translated = str_ireplace('monument_name', 'Место доставки', $translated);
		return $translated;
	}

	// ============== TRANSLATE-FIELDS ===============

	if( function_exists('GSE') ) {
		GSE()::add_translation('subject','Заявка сайта');
		GSE()::add_translation('your-name','Имя');
		GSE()::add_translation('your-phone','Телефон');
		GSE()::add_translation('your-comment','Комментарий');
		GSE()::add_translation('calc-body','Калькулятор');
	}

	// ============== UPDATES-PLUGINS-GRAMPUS ===============

	add_filter( 'http_request_args', function ( $args, $url ) {
		if( strpos($url, 'updates.grampus-server.ru') > -1 )
		{
			$args['reject_unsafe_urls'] = false;
		}
		return $args;
	}, 999, 2 );