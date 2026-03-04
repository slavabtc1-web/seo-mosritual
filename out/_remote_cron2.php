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

request('https://www.mos.ru/ritual/');
$data = request('https://www.mos.ru/ritual/');
//die($data);
$itog_url = preg_match('|<a([^>]+)href="https://www.mos.ru/tender/documents/view/([0-9]+)/">Итоги аукционов</a><|isu',$data,$url) ? $url[2] : false;
if($itog_url){
$data = request('https://www.mos.ru/api/documents/v2/frontend/json/ru/documents?expand=attachments,categories,antitrust&filter={%22id%22:'.$itog_url.'}');

echo "<pre>\n";	
$json = json_decode($data,1);
$sjon_data =[];
//print_r($json);
if(isset($json['items'][0]['attachments'])){
	foreach($json['items'][0]['attachments'] as $attach){
		if(isset($attach['url']) && !empty($attach['url'])){
		$path_parts = pathinfo($attach['url']);
		$fpath = dirname(__file__).'/documents/'.$path_parts['basename'];
		$file_url = 'https://www.mos.ru'.$attach['url'];
		if(!file_exists($fpath)){
		$file_data = request($file_url);	
		if(!empty($file_data) && file_put_contents($fpath,$file_data)){
		$sjon_data[] = ["name"=>$attach['name'],"file"=>"/cemetery_data/documents/".$path_parts['basename']];	
		}
			
		}
		else {
		$sjon_data[] = ["name"=>$attach['name'],"file"=>"/cemetery_data/documents/".$path_parts['basename']];
		//$sjon_data['name'] = $attach['name'];
		//$sjon_data['file'] = "/cemetery_data/documents/".$path_parts['basename'];
					
		}
		echo $attach['name']." - ".$attach['url']." <b>".$path_parts['basename']."</b>\n";
		
		}
		/*
		Array
                                (
                                    [url] => /upload/documents/files/3812/ItogiaykcionovnarazmeshenieSRZ2015.pdf
                                    [name] => Итоги аукционов на размещение СРЗ 2015
                                )
		*/
//print_r(json_decode($data,1));
	}
if(!empty($sjon_data)){
print_r($sjon_data);//exit;	
file_put_contents(dirname(__file__).'/json/pdf_data.json',json_encode($sjon_data));	
}	
	
}
}





?>