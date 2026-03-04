<?php
/**
 * Plugin Name: Метод доставки: Самовывоз+
 * Description: Самовывоз с адресами
 * Version: 1.0.0
 * Author: Grampus Studio
 * Author URI: https://grampus-studio.ru/
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}


if(in_array('woocommerce/woocommerce.php', apply_filters('active_plugins', get_option('active_plugins'))))
{
	/**
	 * Local Pickup Shipping Method.
	 *
	 * A simple shipping method allowing free pickup as a shipping method.
	 *
	 * @class       WC_Shipping_Local_Pickup
	 * @version     2.6.0
	 * @package     WooCommerce/Classes/Shipping
	 */
	class WC_Shipping_Local_Pickup_Extended extends WC_Shipping_Method {

		/**
		 * Constructor.
		 *
		 * @param int $instance_id Instance ID.
		 */
		public function __construct( $instance_id = 0 ) {
			$this->id                 = 'local_pickup_extended';
			$this->instance_id        = absint( $instance_id );
			$this->method_title       = 'Самовывоз+';
			$this->method_description = 'Самовывоз с адресами забора';
			$this->supports           = array(
				'shipping-zones',
				'instance-settings',
				'instance-settings-modal',
			);
			$this->init();
		}

		/**
		 * Initialize local pickup.
		 */
		public function init() {

			// Load the settings.
			$this->init_form_fields();
			$this->init_settings();

			// Define user set variables.
			$this->title      = $this->get_option( 'title' );
			$this->tax_status = $this->get_option( 'tax_status' );
			$this->cost       = $this->get_option( 'cost' );

			// Actions.
			add_action( 'woocommerce_update_options_shipping_' . $this->id, array( $this, 'process_admin_options' ) );
		}

		/**
		 * Calculate local pickup shipping.
		 *
		 * @param array $package Package information.
		 */
		public function calculate_shipping( $package = array() ) {
			$this->add_rate(
				array(
					'label'   => $this->title,
					'package' => $package,
					'cost'    => $this->cost,
				)
			);
		}

		public function return_cats() {
			$array = [];
			$args = array(
				'taxonomy'      => 'cat-cemeteries',
				'parent'        => 0,
			);
			$terms = get_terms( $args );
			
			foreach( $terms as $term ){
				$array[$term->slug] = $term->name;
			}

			return $array;
		}

		/**
		 * Init form fields.
		 */
		public function init_form_fields() {
			$this->instance_form_fields = array(
				'title'      => array(
					'title'       => __( 'Title', 'woocommerce' ),
					'type'        => 'text',
					'description' => __( 'This controls the title which the user sees during checkout.', 'woocommerce' ),
					'default'     => __( 'Local pickup', 'woocommerce' ),
					'desc_tip'    => true,
				),
				'tax_status' => array(
					'title'   => __( 'Tax status', 'woocommerce' ),
					'type'    => 'select',
					'class'   => 'wc-enhanced-select',
					'default' => 'taxable',
					'options' => array(
						'taxable' => __( 'Taxable', 'woocommerce' ),
						'none'    => _x( 'None', 'Tax status', 'woocommerce' ),
					),
				),
				'cost' => array(
					'title'       => __( 'Cost', 'woocommerce' ),
					'type'        => 'text',
					'placeholder' => '0',
					'description' => __( 'Optional cost for local pickup.', 'woocommerce' ),
					'default'     => '',
					'desc_tip'    => true,
				),
				'tax'       => array(
					'title'       => 'Выберите таксономию',
					'type'        => 'select',
					'class'   	  => 'wc-enhanced-select',
					'options'     => $this->return_cats(),
				),
			);
		}
	}


	function add_local_pickup_extended_shipping_method($methods)
    {
        $methods['local_pickup_extended'] = 'WC_Shipping_Local_Pickup_Extended';
        return $methods;
    }
    add_filter('woocommerce_shipping_methods', 'add_local_pickup_extended_shipping_method');

	function checkoutShipptingSelect() {
		$slug = isset($_POST['slug']) ? sanitize_title(wp_unslash($_POST['slug'])) : '';
		
		if(isset($slug)) {
			$query_args = array(
				'numberposts' => -1,
				'post_type'   => 'cemeteries',
				'orderby'     => 'date',
				'order'       => 'DESC',
			);

			if($slug) {
				$query_args['tax_query'] = array(
					array(
						'taxonomy' => 'cat-cemeteries',
						'field'    => 'slug',
						'terms'    => $slug,
					)
				);
			}

			$my_posts = get_posts($query_args);

			// Safety: if term mapping is incomplete, still provide the canonical list.
			if ( empty( $my_posts ) ) {
				unset($query_args['tax_query']);
				$my_posts = get_posts($query_args);
			}
		?>
			<select>
				<?php foreach( $my_posts as $key => $item ) { ?>
					<option <?php if($key == 0) echo 'selected'; ?> data-address="<?php echo get_field('address', $item); ?>" value="<?php echo $item->post_title; ?>"><?php echo $item->post_title; ?></option>
				<?php } ?>
			</select>
			<?php
		}
		wp_die();
	}

	add_action( 'wp_ajax_checkoutShipptingSelect', 'checkoutShipptingSelect' );
	add_action( 'wp_ajax_nopriv_checkoutShipptingSelect', 'checkoutShipptingSelect' );

	function add_wrapper_select_checkout() {
		?>
			<div class="monument-select">

			</div>
		<?php
	}

	add_action( 'woocommerce_checkout_after_customer_details', 'add_wrapper_select_checkout' );

	// ============== ADD SCRIPTS ===============

	
	function plugin_local_pickup_scripts()
	{
		wp_enqueue_script( 'grampus-local-pickup-shipping', plugins_url( 'assets/js/script.js', __FILE__ ), array('jquery'), false, true );
	}
	
	add_action( 'wp_enqueue_scripts', 'plugin_local_pickup_scripts' );
}