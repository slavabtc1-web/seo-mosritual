jQuery(document).ready(function ($) {
	const maxSpaceNub = parseFloat(document.querySelector('.regions_after').getAttribute('data-help-max'));
	const range = document.querySelector('[data-filter-node="regions"]');
	const inputMin = document.querySelector('.regions_before'); 
	const inputMax = document.querySelector('.regions_after'); 
	const min = inputMin.dataset.min;
	const max = inputMax.dataset.max;

	const inputs = [inputMin, inputMax];

	noUiSlider.create(range, { 
			start: [min, max],
			connect: true, 
			range: {
				'min': 0,
				'max': maxSpaceNub
			},
			step: 1,
		}
	)

	range.noUiSlider.on('update', function (values, handle) { 
		inputs[handle].value = parseInt(values[handle]);
	});

	inputMin.addEventListener('change', function () {
		range.noUiSlider.set([this.value, null]);
	});

	inputMax.addEventListener('change', function () {
		range.noUiSlider.set([null, this.value]);
	});

	$('.block-regions .select-item').select2({
		width: '100%',
	});

});

