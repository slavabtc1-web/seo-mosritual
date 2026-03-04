<!DOCTYPE html>
<html <?php language_attributes(); ?>>

<head>
	<meta charset="<?php bloginfo('charset'); ?>">
	<meta name="viewport" content="width=device-width, initial-scale=1">
	<meta name="yandex-verification" content="b712f1f4223a77d9" />
	<?php wp_head(); ?>
</head>

<?php 
	$logo = get_custom_logo();
	$phones = @settings('phones');
?>

<header class="header">
	<div class="header__top">
		<div class="container">
			<div class="header_row">
				<?php if($logo) { ?>
					<div class="header__logo">
						<?php echo $logo; ?>
					</div>
				<?php }
				if(!empty($phones)) { ?>
					<div class="header__phones header-phones">
						<?php foreach($phones as $key => $phone) { ?>
							<a href="<?php echo format('phone', $phone['value']); ?>" class="header-phones__item phone-item">
								<div class="phone-item__top">
									<div class="phone-item__icon">
										<img src="<?php echo get_template_directory_uri() . '/assets/img/icons/svg/phone.svg'; ?>" alt="phone">
									</div>
									<div class="phone-item__number">
										<?php echo $phone['value']; ?>
									</div>
								</div>
								<?php if($phone['name']) { ?>
									<div class="phone-item__bottom">
										<?php echo $phone['name']; ?>
									</div>
								<?php } ?>
							</a>
						<?php
						if($key == 1) break;
						}
					?>
					</div>
				<?php } ?>
				<div class="header__elements">
					<?php get_search_form(); ?>
					<div class="header__btns header-btns">
						<a href="<?=get_permalink(20);?>" class="header-btns__favorites header-btns__item">
							<div class="icon">
								<span class="icon__count"><?=WCFAVORITES()->count_items(); ?></span>
								<div class="icon__svg">
									<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
										<path d="M12 8.19431C10 3.49988 3 3.99988 3 9.99991C3 15.9999 12 20.9999 12 20.9999C12 20.9999 21 15.9999 21 9.99991C21 3.99988 14 3.49988 12 8.19431Z" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
									</svg>
								</div>
							</div>
						</a>
						<a href="<?=wc_get_cart_url(); ?>" class="header-btns__cart header-btns__item">
							<div class="icon">
								<div id="cart-count" class="icon__count"><?php echo WC()->cart->get_cart_contents_count(); ?></div>
								<div class="icon__svg">
									<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
										<path d="M3 3H3.26835C3.74213 3 3.97922 3 4.17246 3.08548C4.34283 3.16084 4.48871 3.2823 4.59375 3.43616C4.71289 3.61066 4.75578 3.84366 4.8418 4.30957L7.00004 16L17.4195 16C17.8739 16 18.1016 16 18.2896 15.9198C18.4554 15.8491 18.5989 15.7348 18.7051 15.5891C18.8255 15.424 18.8763 15.2025 18.9785 14.7597L20.5477 7.95972C20.7022 7.29025 20.7796 6.95561 20.6946 6.69263C20.6201 6.46207 20.4639 6.26634 20.256 6.14192C20.0189 6 19.6758 6 18.9887 6H5.5M18 21C17.4477 21 17 20.5523 17 20C17 19.4477 17.4477 19 18 19C18.5523 19 19 19.4477 19 20C19 20.5523 18.5523 21 18 21ZM8 21C7.44772 21 7 20.5523 7 20C7 19.4477 7.44772 19 8 19C8.55228 19 9 19.4477 9 20C9 20.5523 8.55228 21 8 21Z" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
									</svg>
								</div>
							</div>
						</a>
					</div>
				</div>
				<?php if(!empty($phones) && is_array($phones)) { ?>
					<a href="<?php echo format('phone', $phones[0]['value']) ?>" class="call-button-fixed btn-main">
						Позвонить
					</a>
				<?php } ?>
				<div class="header__mobile">
					<span></span>
				</div>
			</div>
		</div>
	</div>
	<?php if (has_nav_menu('header-menu')) { ?>
		<div class="header__bottom">
			<div class="container">
				<?php 
					wp_nav_menu([
						'theme_location'  => 'header-menu',
						'menu_class'      => 'header__menu',
						'menu_id'         => 'header-menu',
						'container'       => false,
						'depth'           => 2,
					]);
				?>
			</div>
		</div>
	<?php } ?>
</header>