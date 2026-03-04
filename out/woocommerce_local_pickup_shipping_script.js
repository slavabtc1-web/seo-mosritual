// Подгрузка кладбища в CHECKOUT
jQuery(document).ready(function ($) {

    $('body').on('click', '.woocommerce-checkout #shipping_method label', function() {
        var slug = $(this).attr('data-slug');

        if(slug !== 'false') {
            ajaxSelect(slug);
        }
        else {
            $('.woocommerce-checkout .monument-select').html('');
            $('.woocommerce-checkout [name="monument_name"]').val('');
        }
    });

    $('form[name="checkout"]').on('submit', function(e) {
        $('.woocommerce-checkout [name="monument_name"]').val($('.monument-select select').val());
    });
    
    $(document.body).on('change', '.woocommerce-checkout .monument-select select', function(e) {
        $('.woocommerce-shipping-fields input[name="shipping_address_1"]').val($(this).find('option:selected').attr('data-address'));
    });

    $(document.body).on('updated_checkout', function(e) {
        initCheckoutSelects();		
    });

    function ajaxSelect(slug) {
        $('.woocommerce-checkout .monument-select').html('');

        $.ajax({
            url: '/wp-admin/admin-ajax.php',
            data: { 
                action: 'checkoutShipptingSelect',
                slug: slug,
            },
            type: 'POST',
            success: function (data) {
                $('.woocommerce-checkout .monument-select').html(data);
                
                let address = $('.woocommerce-checkout .monument-select').find('select option[selected]').attr('data-address');
                $('.woocommerce-shipping-fields input[name="shipping_address_1"]').val(address);
            },
        });
    }

    function initCheckoutSelects() {
        var items = $('#shipping_method').find('label[data-slug]');
        
        items.each(function(index, el) {
            if($(el).siblings('input').is(':checked') || $(el).siblings('input').attr('type') == 'hidden') {
                var slug = $(el).attr('data-slug');

                if(slug !== 'false') {
                    ajaxSelect(slug);
                }
                else {
                    $('.woocommerce-checkout .monument-select').html('');
                }
            }
        });
    }
});