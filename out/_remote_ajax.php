<?php
error_reporting(0);
define('IS_AJAX', isset($_SERVER['HTTP_X_REQUESTED_WITH']) && strtolower($_SERVER['HTTP_X_REQUESTED_WITH']) == 'xmlhttprequest');
				/*
				
				Собственно это Backend подбора участков. Код кривоват, табуляция не соблюдена. прошу не судить строго)))
				Если возникнут вопросы - Telegram https://gunslingeris.t.me/
				
				*/
$s2a = [
"1,00x0,80"=>"0,80",
"1,10x0,80"=>"0,88",
"1,10x0,80"=>"0,88",
"2,00x1,00"=>"2,00", 
"2,10x1,00"=>"2,10",
"2,50x1,00"=>"2,50", 
"2,60x1,00"=>"2,60", 
"2,00x1,80"=>"3,60", 
"2,20x2,00"=>"4,40",
"2,60x1,80"=>"4,68",
"6,00x1,00"=>"6,00",
"2,60x2,40"=>"6,24",
"3,60x2,60"=>"9,36"
];



header('Content-Type: application/json');
if(!IS_AJAX or $_SERVER['REQUEST_METHOD'] !='POST') {
	$json_data = array('error'=>true, 'error_message'=>'Incoming data error');
	echo json_encode($json_data);
	exit;
	}
	
	if(!file_exists(dirname(__file__)."/settings.json.php")){
		
	$json_data = array('error'=>true, 'error_message'=>'Service temporarily unavailable');
	echo json_encode($json_data);
	exit;	
	}
include dirname(__file__)."/settings.json.php";

$props = isset($cemetery_settings_str['props']['pageProps']['initialState']['Common']) ? $cemetery_settings_str['props']['pageProps']['initialState']['Common'] : false;

	if(!$props){
		
	$json_data = array('error'=>true, 'error_message'=>'Configuration data error');
	echo json_encode($json_data);
	exit;	
	}
	
	
	if(!file_exists(dirname(__file__)."/json/data.json")){
		
	$json_data = array('error'=>true, 'error_message'=>'Cannot find database. Please contact administrator');
	echo json_encode($json_data);
	exit;	
	}
	
	$big_data = json_decode(file_get_contents(dirname(__file__)."/json/data.json"),1) ? json_decode(file_get_contents(dirname(__file__)."/json/data.json"),1) : false;
	
	if(!$big_data){
		
	$json_data = array('error'=>true, 'error_message'=>'Database is corrupted. Please contact administrator');
	echo json_encode($json_data);
	exit;	
	}

class Stdlib_Array
{
    public static function multiSearch(array $array, array $pairs)
    {
        $found = array();
        foreach ($array as $aKey => $aVal) {
            $coincidences = 0;
            foreach ($pairs as $pKey => $pVal) {
                if (array_key_exists($pKey, $aVal) && $aVal[$pKey] == $pVal) {
                    $coincidences++;
                }
            }
            if ($coincidences == count($pairs)) {
                $found[$aKey] = $aVal;
            }
        }

        return $found;
    }    
}	
	
$page = isset($_GET['page']) && $_GET['page'] > 0 ? intval($_GET['page']) : 2;	
$intermentTypeId = isset($_POST['intermentTypeId']) && is_array($_POST['intermentTypeId']) ? $_POST['intermentTypeId'] : false;
$intermentTypeId = $intermentTypeId && count($intermentTypeId) < 2 ? $intermentTypeId : false;
$forAuction = isset($_POST['forAuction']) && is_array($_POST['forAuction']) ? $_POST['forAuction'] : false;
$forAuction = $forAuction && count($forAuction) < 2 ? $forAuction : false;

$size = isset($_POST['size']) && is_array($_POST['size']) ? $_POST['size'] : false;
$area = isset($_POST['area']) && is_array($_POST['area']) ? $_POST['area'] : false;
$cemetery = isset($_POST['cemetery']) && is_array($_POST['cemetery']) ? $_POST['cemetery'] : false;
$priceFrom = isset($_POST['priceFrom']) && floatval(preg_replace('|,|','.',$_POST['priceFrom'])) > 0 ? floatval(preg_replace('|,|','.',$_POST['priceFrom'])) : false;
$priceTo = isset($_POST['priceTo']) && floatval(preg_replace('|,|','.',$_POST['priceTo'])) > 0 ? floatval(preg_replace('|,|','.',$_POST['priceTo'])) : false;
$bad_key = [];
$good_key = [];
	/***********************Фильтруем участки по кладбищам***********************/
	$cemetery_ids = []; //Создаем массив для айдишек кладбищ
	$intermentType_ids = []; //Создаем массив для айдишек кладбищ, если выбран тип захоронения
	if($area && $cemetery) {  //Если выбраны и округ и кладбище	
	foreach($area as $akey){
	foreach($cemetery as $key){
		//echo $key." = ".$props['cemeteries'][$key]['areaId']." = ".$props['areas'][$akey]['id']."\n";
		if(isset($props['cemeteries'][$key]['areaId']) && $props['cemeteries'][$key]['areaId'] == $props['areas'][$akey]['id']){
		$cemetery_ids[] = $props['cemeteries'][$key]['id'];	//Добавляем ID кладбища в массив, если выбранное кладбище присутствует в выбранном округе
		}
	}
	}
	}
	elseif($area) {  //Если выбран округ	
	foreach($area as $key){
		foreach($props['cemeteries'] as $ckey){
			if(isset($ckey['id'])){
		if($ckey['areaId'] == $props['areas'][$key]['id']){
			//echo $ckey['id']."] = ".$props['areas'][$key]['id']."\n";
		$cemetery_ids[] = $ckey['id'];	//Добавляем ID кладбища в массив, если кладбище присутствует в выбранном округе
		}
		}
		}
	}
	}
	
	elseif($cemetery) {  //Если выбрано кладбище	
	foreach($cemetery as $key){
		
		$cemetery_ids[] = $key;	//Добавляем все ID кладбища в массив
		
		
	}
	}
	
	else {  //Если не выбраны ни округ ни кладбище	
	
		foreach($props['cemeteries'] as $ckey){
		$cemetery_ids[] = $ckey['id'];	//Добавляем все ID кладбища в массив
		
		}
	
	}
	
	if($intermentTypeId && isset($intermentTypeId[0])){ //Если выбран тип захоронения
	foreach($props['intermentTypes'][$intermentTypeId[0]]['cemeteryIds'] as $int){
		$intermentType_ids[] = $int;
		
	}	
	}
	
	$cemetery_array = [];
	if(empty($intermentType_ids)){
		$cemetery_array = $cemetery_ids; //Финальный массив ID кладбищ если не выбран тип захоронения
	}
	else {
	foreach($intermentType_ids as $itid){
		if(in_array($itid,$cemetery_ids)){	
		$cemetery_array[] = $itid;	//Добавляем ID кладбища в массив, если кладбище присутствует в выбранном типе захоронения
		}
		
	}	
	}
	
	
	
	/***********************Фильтруем участки по кладбищам***********************/ 
$pos=0;
$total=0;
$html_data = "";
$modal_data = [];
$filtered_big_data = [];
foreach($big_data['list'] as $b_data){
	if(in_array($b_data['cemeteryId'],$cemetery_array)){
		if(!isset($intermentTypeId[0]) && !isset($forAuction[0])){
	$filtered_big_data[] = $b_data;	
	
		}
		elseif(isset($intermentTypeId[0])){
			
			if($b_data['intermentTypeId'] == $intermentTypeId[0]){
		$filtered_big_data[] = $b_data;	
		
		}
		}
		
		elseif(isset($forAuction[0])){ //Если выбран порядок предоставления участка
			
			if($b_data['forAuction'] == $forAuction[0]){
		$filtered_big_data[] = $b_data;	
		
		}
		}
	
	}
	
}
$filt = false;
if(!empty($filtered_big_data)){	
if($size){ //если выбраны размеры
$filt = true;
$fbd =[];	
		$sizeX=[];
		foreach($size as $szf){
		$props['sizes'][$szf]['sizeX'] = preg_replace('|,|','.',$props['sizes'][$szf]['sizeX']);
		$props['sizes'][$szf]['sizeY'] = preg_replace('|,|','.',$props['sizes'][$szf]['sizeY']);
		
		$sizeX[] = ["sizeX"=>(floatval($props['sizes'][$szf]['sizeX'])*100),"sizeY"=>(floatval($props['sizes'][$szf]['sizeY'])*100),"intermentTypeId"=>$props['sizes'][$szf]['intermentTypeId']];	
		}		
				
					foreach($sizeX as $sz){
					$fbd[] = Stdlib_Array::multiSearch($filtered_big_data, array('sizeX' => ''.$sz['sizeX'].'', 'sizeY' => ''.$sz['sizeY'].''));
					}
					
					
					
				
		}	
}

$filtered_big_data = !empty($fbd) ? $fbd : $filtered_big_data;

$filtered_big_data = $filt ? call_user_func_array('array_merge', $filtered_big_data) : $filtered_big_data;
if($priceFrom or $priceTo){
if($priceFrom && $priceTo){
	$ffdd =[];
foreach($filtered_big_data as $prtf) {
	$price_name = $prtf['forAuction'] == true ? 'auctionCost' : 'sellingCost';
	if($prtf[$price_name] >=$priceFrom && $prtf[$price_name] <= $priceTo){
	$ffdd[] = $prtf;	
	}
}
}

elseif($priceFrom){
	$ffdd =[];
foreach($filtered_big_data as $prtf) {
	$price_name = $prtf['forAuction'] == true ? 'auctionCost' : 'sellingCost';
	if($prtf[$price_name] >=$priceFrom){
	$ffdd[] = $prtf;	
	}
}
$filtered_big_data = !empty($ffdd) ? $ffdd : [];
}

elseif($priceTo){
	
	$ffdd =[];
foreach($filtered_big_data as $prtf) {
	$price_name = $prtf['forAuction'] == true ? 'auctionCost' : 'sellingCost';
	if($priceTo >=$prtf[$price_name]){
		//echo $priceTo." = ".$prtf[$price_name]."\n";
	$ffdd[] = $prtf;	
	}
}
$filtered_big_data = !empty($ffdd) ? $ffdd : [];
}

}


$filtered_big_data = !empty($ffdd) ? $ffdd : $filtered_big_data;	 

$total = !empty($filtered_big_data) ? count($filtered_big_data) : 0; //Сколько записей получили на выходе
$items_in_page = 10; //Сколько записей отображать на страницу
if($total>10){
	
$pages = ceil($total/$items_in_page); //Сколько страниц 
$start = ($page-1)*$items_in_page; //С какой позиции массива стартуем
if($page < $pages){
$end = ($page-1)*$items_in_page+$items_in_page; //На какой позиции заканчиваем выборку
}
else {$end = $total;}
}
else {
$pages = 1;
$start = 0;
$end=$total;	
}


for($i=$start; $i<$end; $i++){ //Запуск выборки

$fa = $filtered_big_data[$i]['forAuction'] == true ? 'По итогам открытого аукциона' : 'На основании свидетельства о смерти (без торгов)';
$fa_name = $filtered_big_data[$i]['forAuction'] == true ? 'Начальная стоимость аукциона' : 'Единовременная плата';
$vid = $filtered_big_data[$i]['intermentTypeId'] == 2 ? 'Урной' : 'Гробом';
$prc = $filtered_big_data[$i]['forAuction'] == true ? 'от '.$filtered_big_data[$i]['auctionCost'] : $filtered_big_data[$i]['sellingCost'];
$mprc = $filtered_big_data[$i]['forAuction'] == true ? $filtered_big_data[$i]['auctionCost'] : $filtered_big_data[$i]['sellingCost'];
$plo = $s2a[(floatval($filtered_big_data[$i]['sizeX'])/100).'x'.(floatval($filtered_big_data[$i]['sizeY'])/100)].' ('.(floatval($filtered_big_data[$i]['sizeX'])/100).'x'.(floatval($filtered_big_data[$i]['sizeY'])/100).')';

$modal_data[$filtered_big_data[$i]['id']]=[
        "modal_caption" => $filtered_big_data[$i]['caption'],
		"modal_cemetery" => $props['cemeteries'][$filtered_big_data[$i]['cemeteryId']]['name'], 
		"quarterCaption" => $filtered_big_data[$i]['quarterCaption'],
		"modal_hillsCount" => $filtered_big_data[$i]['hillsCount'],
		"modal_size" => $plo." м²",
		"modal_intermentType" => $vid,
		"modal_forAuction" => $fa,
		"forAuction" => $fa_name,
		"modal_price" => $mprc." ₽"];

$html_data.='<tr>
<td style="width: 100%;"><a style="font-size: 18px;color: #B3504B;" class="red" title="Подробнее об участке" onclick="OpenMe(\''.$filtered_big_data[$i]['id'].'\');">'.$filtered_big_data[$i]['caption'].'</a><br/>
'.$fa.'</td>
<td>'.$props['cemeteries'][$filtered_big_data[$i]['cemeteryId']]['name'].'</td>
<td class="text-nowrap">'.$plo.'</td>
<td class="text-nowrap">'.$prc.' ₽</td>
</tr>';	
/*
[id] => 675259
                    [caption] => СП/083/2.1.1/0032 //Наименование участка
                    [quarterCaption] => 2.1 //Квартал
                    [forAuction] => //Если false - На основании свидетельства о смерти (без торгов), true - По итогам открытого аукциона
                    [auctionCost] => 51912.96  //Начальная стоимость аукциона
                    [sellingCost] => 103825.92 //Цена продажи  Единовременная плата:
                    [sizeX] => 110 //Размеры участка
                    [sizeY] => 80  //Размеры участка
                    [cemeteryId] => 83 //ID кладбища
                    [hillsCount] => 1  //На скольких человек
                    [intermentTypeId] => 2 //Тип захоронения (1 - гробом, 2 - урной)
                    [lat] => 55.493462309582
                    [lon] => 37.496553541263
					*/
					

	
	
	
}

if(!empty($html_data)){
$nextpage = $page < $pages ? ($page+1) : false;	
$prevpage = $page > 1 ? ($page-1) : false;
$json_data = array(  //Формируем json обьект для дальнейшей работы в frontend
'response'=>'true',
'rows'=>$total,
'start'=>$start,
'end'=>$end,
'pages'=>$pages,
'nextpage'=>$nextpage,
'prevpage'=>$prevpage,
'html_data'=>'<tr></tr>'.$html_data, //отправляем элементы таблицы в frontend
'modal_data'=>json_encode($modal_data),
);
echo json_encode($json_data);
exit;	
}

else {

	
$json_data = array( //Если результатов не нашлось - отправляем пустой ответ
'response'=>'true',
'rows'=>0,
);
echo json_encode($json_data);
exit;	
	
}




?>
