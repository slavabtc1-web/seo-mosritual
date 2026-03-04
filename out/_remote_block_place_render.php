<?=$pdfjson ? '<script type="application/json" id="pdfData">'.$pdfjson.'</script>' : ''?>
<?=(!empty(get_post_type()) && get_post_type() == 'cemeteries') ? '<div id="cemetery_name" style="display: none">'.get_the_title().'</div>' : ''?>
<script type="application/json" id="mData"></script>
<div class="block-regions">
	<h2 class="block-title block-regions__title">
		Участки для размещения семейных (родовых) захоронений 
	</h2>
	
	<form action="#" id="cemeteryForm">
	<div class="block-regions__body">
		<div class="block-regions__selects selects-wrapper">
			<div class="selects-wrapper__item select-body">
				<div class="select-body__wrapper">
					<h6 class="select-body__title">
						Тип захоронения
					</h6>
					<select class="select-body__item select-item" title="Все типы" id="intermentTypeId" name="intermentTypeId[]" multiple>
						
						<option value="1">Гробом</option>
						<option value="2">Урной</option>
						
					</select>
				</div>
			</div>
			<div class="selects-wrapper__item select-body">
				<div class="select-body__wrapper">
					<h6 class="select-body__title">
						Площадь/размер захоронения
					</h6>
					<select class="select-body__item select-item" title="Все варианты" id="size" name="size[]" multiple>
						
					</select>
				</div>
			</div>
			<div class="selects-wrapper__item select-body">
				<div class="select-body__wrapper">
					<h6 class="select-body__title">
						Порядок предоставления участка
					</h6>
					<select class="select-body__item select-item" title="Все варианты" id="forAuction" name="forAuction[]" multiple>
						
						<option value="0">На основании свидетельства о смерти (без торгов)</option>
						<option value="1">По итогам открытого аукциона</option>
					</select>
				</div>
			</div>
			<div class="selects-wrapper__item select-body">
				<div class="select-body__wrapper">
					<h6 class="select-body__title">
						Административный округ
					</h6>
					<select class="select-body__item select-item" title="Все округа" id="area" name="area[]" multiple>
						
					</select>
				</div>
			</div>
			<div class="selects-wrapper__item select-body">
				<div class="select-body__wrapper">
					<h6 class="select-body__title">
						Кладбища
					</h6>
					<select class="select-body__item select-item" title="Все кладбища" id="cemetery" name="cemetery[]" multiple>
						
					</select>
				</div>
			</div>
		</div>
		<div class="block-regions__bottom regions-bottom">
			<div class="regions-bottom__left">
				<h6 class="regions-bottom__title">Стоимость</h6>
				<div class="regions-bottom__slider range-slider" data-filter-node="regions"></div>
				<div class="regions-bottom__inputs inputs price range">
					<div class="regions-bottom__search group">
						<input class="regions_before" data-type="min" type="number" data-min="" placeholder="от" value="" title="от" id="priceFrom" name="priceFrom">
					</div>
					<div class="regions-bottom__search group">
						<input class="regions_after" data-type="max" type="number" data-help-max="50000000" data-max="50000000" placeholder="до" value="50000000" title="до" id="priceTo" name="priceTo">
					</div>
				</div>
			</div>
			<div class="regions-bottom__right">
				<button class="btn-main find-region">Найти участок</button></form>
				<div class="btn-white auction-results" data-toggle="collapse" href="#AuctionResults" role="button" aria-expanded="true" aria-controls="AuctionResults">Итоги аукционов</div>
				
					
			</div>
		</div>
		
	</div>
	
	
			<div class="inner-text-content clearfix ">

			
			 
			
			<table class="table table-bordered new-table-striped collapse hide" id="AuctionResults">
				<tbody style="width:100%;">
				
				
				</tbody>
			</table>
			
		
			</div>
	
	 
			
			
	
		<div class="coffinn" sytle="margin-top: 15px;">
				
			<span class="itogo" id="itogo" style="display: none;">Найдено участков: <span id="total_rows" class="allSumm">0</span> </span>
			
		</div>
	<table id="cemeteryTable" style="display:none;" class="table table-bordered new-table-striped table-responsive">
		<thead>
			<tr><th>Номер участка</th><th>Кладбище</th><th>Размер</th><th>Стоимость</th></tr>
		</thead>
	<tbody id="cemeteryTableBody">
		<tr>
			<td><span class="red">Участок №СП/027/8.1.20/0001</span><br/>
			На основании свидетельства о смерти (без торгов)</td>
			<td>Востряковское (Центральное)</td>
			<td>0,88 (1,10 × 0,80)</td>
			<td>151 163,58 ₽</td>
		</tr>


	</tbody>

	</table>
	
<div id="page-selection" style="display: flex;">
    
    
</div>
</div>



<!-- Modal -->
<div class="modal fade" id="exampleModalCenter" tabindex="-1" role="dialog" aria-labelledby="exampleModalCenterTitle" aria-hidden="true">
  <div class="modal-dialog modal-dialog-centered modal-lg" role="document">
    <div class="modal-content">
      <div class="modal-header isbtn">
        <h5 class="modal-title text-white" id="modal_caption">Участок № СП/040/2.1.15/0001</h5>
        
        <button type="button" class="close" data-dismiss="modal" aria-label="Close">
          <span aria-hidden="true">&times;</span>
        </button>
      </div>
      <div class="modal-body">
  <div class="container-fluid">
      <div class="hrow coffin">
      
      <dt class="col-6">Кладбище</dt>
  <dd class="col-6" id="modal_cemetery">Захарьинское, квартал <span id="quarterCaption">2.1</span></dd>
    </div>
    <div class="hrow coffin">
    <dt class="col-6">Количество захоронений</dt>
  <dd class="col-6" id="modal_hillsCount">1</dd>
    </div>
    <div class="hrow coffin">
    <dt class="col-6">Площадь</dt>
  <dd class="col-6" id="modal_size">0,88 (1,10 × 0,80) м²</dd>
    </div>
    <div class="hrow coffin">
    <dt class="col-6">Вид захоронения</dt>
  <dd class="col-6" id="modal_intermentType">Урной</dd>
    </div>
    <div class="hrow coffin">
    <dt class="col-6">Порядок предоставления</dt>
  <dd class="col-6" id="modal_forAuction">По итогам открытого аукциона</dd>
    </div>
    <div class="hrow coffin">
    <dt class="col-6" id="forAuctionName">Начальная стоимость аукциона</dt>
  <dd class="col-6 red" id="modal_price">52 032,29 ₽</dd>
    </div>
    
    <div class="hrow coffin">
      <div class="col-sm-12 col-md-6 col-lg-4"><a href="" id="ascrinLeft" target="_blank"><img id="scrinLeft" src="" class="img-thumbnail"/></a>
      <p>Левое фото</p>
      </div>
      <div class="col-sm-12 col-md-6 col-lg-4"><a href="" id="ascrinMain" target="_blank"><img id="scrinMain" src="" class="img-thumbnail"/></a>
      <p>Центральное фото</p>
      </div>
      <div class="col-sm-12 col-md-6 col-lg-4"><a href="" id="ascrinRight" target="_blank"><img id="scrinRight" src="" class="img-thumbnail"/></a>
      <p>Правое фото</p>
      </div>
    </div>
    
    <div id="callCemetery" style="display: none;" class="form">
	<script>!function(a,m,o,c,r,m){a[o+c]=a[o+c]||{setMeta:function(p){this.params=(this.params||[]).concat([p])}},a[o+r]=a[o+r]||function(f){a[o+r].f=(a[o+r].f||[]).concat([f])},a[o+r]({id:"1289290",hash:"9ee4ceca40fa6e38b345a12d50f001bc",locale:"ru"}),a[o+m]=a[o+m]||function(f,k){a[o+m].f=(a[o+m].f||[]).concat([[f,k]])}}(window,0,"amo_forms_","params","load","loaded");</script>
	<script id="amoforms_script_1289290" async="async" charset="utf-8" src="https://forms.amocrm.ru/forms/assets/js/amoforms.js?1707922790"></script>

		<div id="amo_f">
	 		</div>
     
	 </div>
	 
	 
    
    <div class="alert alert-success" style="display: none" id="successResult">
        <b>Спасибо</b><br/>
        Заявка отправлена.<br/>
        С вами свяжутся в ближайшее время
    </div>
    
  </div>
</div>
      <div class="modal-footer">
        <button type="button" class="btn-white" data-dismiss="modal">Закрыть</button>
        <button type="button" id="callCemeteryButton" class="btn-main isbtn text-white">Приобрести</button>
      </div>
    </div>
  </div>
</div>

