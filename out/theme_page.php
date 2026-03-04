<?php get_header(); ?>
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
            <div class="title-page"><h1><?php the_title(); ?></h1></div>
        <?php } the_content(); ?>
    </div>
<?php get_footer(); ?>