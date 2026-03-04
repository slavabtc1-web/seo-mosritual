<?php
class BlockPlaceLayout2
{
	public function __construct()
	{
		add_action('acf/init', array($this, '_register'));
		add_action('acf/init', array($this,'_init_fields'));
	}

	public function _register()
	{
		acf_register_block_type(
			array(
				'name'              => 'block-place-layout-2',
				'title'             => 'Блок: место на кладбище (верстка part-2)',
				'description'       => 'Показывает место на кладбище (верстка part-2)',
				// 'post_types'        => array(),
				'render_callback'   => array($this, '_render'),
				'category'          => 'theme-blocks',
				'icon'              => 'format-aside',
				'mode'              => 'edit',
				'align'             => 'wide',
				'supports'          => array(
					'align' => array('wide','full'),
					'mode'  => true,
				),
				'enqueue_assets'    => array($this, '_enqueue_assets'),
			)
		);
	}

	public function _enqueue_assets()
	{
		global $GS;
		$tpath = wp_normalize_path(get_template_directory());
		$cpath = wp_normalize_path(__DIR__);
		$path = explode($tpath,$cpath)[1];
		wp_enqueue_style('theme/block-place-layout-2',GSE()::theme_uri().$path.'/block.css',array(),2);
		wp_enqueue_style('theme/block-place-layout-2-bootstr',GSE()::theme_uri().$path.'/bootstrap.min.css',array(),2);
		wp_enqueue_style('theme/block-place-layout-2-bootstr-sel',GSE()::theme_uri().$path.'/bootstrap-select.min.css',array(),2);
		wp_enqueue_style('theme/block-place-layout-2-cust',GSE()::theme_uri().$path.'/cust.css',array(),2);
		wp_enqueue_script('theme/block-place-layout-2',GSE()::theme_uri().$path.'/block.js',array(),2);
		wp_enqueue_script('theme/block-place-layout-2-cemet',GSE()::theme_uri().$path.'/cemetery.js',array(),11);
		wp_enqueue_script('theme/block-place-layout-2-bootstr-js',GSE()::theme_uri().$path.'/bootstrap.min.js',array(),2);
		wp_enqueue_script('theme/block-place-layout-2-bootstr-sel-js',GSE()::theme_uri().$path.'/bootstrap-select.min.js',array(),2);
		return;
	}

	public function _render($block, $content = '', $is_preview = false)
	{
		$id = $block['id'];
		$pdfjson = file_exists(ABSPATH.'/cemetery_data/json/pdf_data.json') ? file_get_contents(ABSPATH.'/cemetery_data/json/pdf_data.json') : false;
		include 'render.php';
	}

	public function _init_fields()
	{
		
	}
}

return new BlockPlaceLayout2();
?>