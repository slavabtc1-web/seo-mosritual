<?php
set_time_limit(0);
header('Content-Type: text/html; charset=utf8');
function request($url,$method="GET",$header=false,$ajax=false,$post=false){ 
global $settings,$test_settings,$proxycntr,$proxynum;

$xml = ($ajax== true) ? 'XMLHttpRequest' : 'http';
$hd = ($post== true) ? 'application/json' : 'text/html';
$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, $url);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, 1);
curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 15);
curl_setopt($ch, CURLOPT_FOLLOWLOCATION, 0);
curl_setopt($ch, CURLOPT_HTTP_VERSION, CURL_HTTP_VERSION_1_1);
curl_setopt($ch, CURLOPT_HEADER, $header);
curl_setopt($ch, CURLOPT_COOKIEJAR, dirname(__file__).'/tmp/cookie.dat');
curl_setopt($ch, CURLOPT_COOKIEFILE, dirname(__file__).'/tmp/cookie.dat');
curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
curl_setopt($ch, CURLOPT_SSL_VERIFYHOST, false);
switch(strtoupper($method)){
	default:
	curl_setopt($ch, CURLOPT_CUSTOMREQUEST, "GET");
	break;
	case 'POST':
	curl_setopt($ch, CURLOPT_POST , 1);
	curl_setopt($ch, CURLOPT_POSTFIELDS , $post);
	break;
	
	case 'PUT':
	curl_setopt($ch, CURLOPT_CUSTOMREQUEST, "PUT");
	curl_setopt($ch, CURLOPT_POSTFIELDS , $post);
	break;

}

curl_setopt($ch, CURLOPT_ENCODING, 'gzip,deflate,sdch' );
$headers = array(
'Accept-Encoding: gzip, deflate, lzma, sdch',
'Accept-Encoding: gzip, deflate, br',
'Referer: https://www.mos.ru/',
'x-caller-id: ritual-app',
'Origin: https://www.mos.ru',
'Sec-Fetch-Dest: empty',
'Sec-Fetch-Mode: cors',
'Sec-Fetch-Site: same-site',
'Pragma: no-cache',
'Cache-Control: no-cache',
'Content-Type: '.$hd,
'Accept-Language: ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:105.0) Gecko/20100101 Firefox/105.0',
'Accept: */*',
'Connection: keep-alive',
'X-Requested-With: '.$xml
);
curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
$data = curl_exec($ch);
print_r(curl_error($ch));
curl_close($ch);

return $data;

}
echo "<pre>";
//print_r(json_decode($str,1));
//exit;







$post = [
"order" => "cost-asc",
"page" => "1",
"pageSize" => "1"
];

/*
[id] => 675259
                    [caption] => СП/083/2.1.1/0032 //Наименование участка
                    [quarterCaption] => 2.1 //Квартал
                    [forAuction] => //Если false - На основании свидетельства о смерти (без торгов), true - По итогам открытого аукциона
                    [auctionCost] => 51912.96
                    [sellingCost] => 103825.92 //Цена продажи
                    [sizeX] => 110 //Размеры участка
                    [sizeY] => 80  //Размеры участка
                    [cemeteryId] => 83 //ID кладбища
                    [hillsCount] => 1  //На скольких человек
                    [intermentTypeId] => 2 //Тип захоронения (1 - гробом, 2 - урной)
                    [lat] => 55.493462309582
                    [lon] => 37.496553541263
*/


//request('https://mos.ru/ritual/');
$data = request('https://easritual.mos.ru/eas-public-api/places/pages','post',0,0,json_encode($post));
$json = json_decode($data,1);
if(isset($json['pagination']['selectedRows'])){
	
	$post = [
	"order" => "cost-asc",
	"page" => "1",
	"pageSize" => $json['pagination']['selectedRows'] //Ставим максимальное количество записей
	//"pageSize"=>200
	];
$data = request('https://easritual.mos.ru/eas-public-api/places/pages','post',0,0,json_encode($post));
$json = json_decode($data,1);	
//echo "<pre>";
//print_r($json); exit;
//echo $data;
if(isset($json['list'])){
	file_put_contents(dirname(__file__).'/json/data.json',$data);
	//<script id="__NEXT_DATA__" type="application/json">
	foreach($json['list'] as $list){
		if(!file_exists(dirname(__file__).'/json/'.$list['id'].'.json')){
		$ldata = request('https://www.mos.ru/ritual/place/'.$list['id'].'/?view=scheme');
		$lldata = preg_match('|<script id="__NEXT_DATA__" type="application/json">(.*?)</script>|isu',$ldata,$line) ? json_decode($line[1],1) : false;
		if($lldata){
			
			echo json_encode($lldata['props']['pageProps']['initialState']['Place'])."<br/>\n";
	//echo $lldata."<br/><br/><br/>\n\n\n";
file_put_contents(dirname(__file__).'/json/'.$list['id'].'.json',json_encode($lldata['props']['pageProps']['initialState']['Place']));	
		}
		else {echo "############## ".htmlspecialchars($ldata)." #####################"; exit;}
	}
	}
//print_r($json['list']);
echo "Parsing is ended (".count($json['list'])." rows)\n";	
}
}




?>