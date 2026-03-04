<?php
include(dirname(__FILE__)."/imc.php");
$id = isset($_GET['id']) && $_GET['id'] > 0 ? intval($_GET['id']) : false;
$sc = isset($_GET['key']) && $_GET['key'] > 0 && $_GET['key'] <=3 ? intval($_GET['key']) : false;

function is_valid_jpeg($path){
    if(!file_exists($path) || filesize($path) < 1024){
        return false;
    }
    $img_info = @getimagesize($path);
    return is_array($img_info) && isset($img_info[2]) && $img_info[2] == IMAGETYPE_JPEG;
}

function load_place_data_from_mos($place_id){
    $place_id = intval($place_id);
    if($place_id <= 0){
        return false;
    }
    $raw = request('https://www.mos.ru/api/ritual-forms/v1/eas-public-api-get/places/get?id='.$place_id);
    if(empty($raw)){
        return false;
    }
    $decoded = json_decode($raw, true);
    if(!$decoded || !is_array($decoded)){
        return false;
    }
    if(isset($decoded['error']) && $decoded['error']){
        return false;
    }
    $place = $decoded;
    if(empty($place['photos']) || !is_array($place['photos'])){
        return false;
    }
    return $place;
}

function fetch_photo_content($photo_id){
    $photo_id = intval($photo_id);
    if($photo_id <= 0){
        return false;
    }
    return request('https://www.mos.ru/api/ritual-forms/v1/eas-public-api-get/photos/get?id='.$photo_id);
}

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


if(!$id or !$sc){
	header('Content-Type: application/json');	
	$json_data = array('error'=>true, 'error_message'=>'Bad data parameters');
	echo json_encode($json_data);
	exit;	
	}
	
if(!file_exists(dirname(__file__)."/json/".$id.".json")){
	header('Content-Type: application/json');	
	$json_data = array('error'=>true, 'error_message'=>'Bad request data');
	echo json_encode($json_data);
	exit;	
	}
	
	$json = json_decode(file_get_contents(dirname(__file__)."/json/".$id.".json"),1);
    if(!is_array($json) || !isset($json['photos']) || !is_array($json['photos']) || empty($json['photos'])){
        $fresh_place = load_place_data_from_mos($id);
        if($fresh_place){
            $json = $fresh_place;
            @file_put_contents(dirname(__file__)."/json/".$id.".json", json_encode($json));
        }
    }
	//echo "<pre>";
	$sc_id = isset($json['photos'][$sc-1]['typeId']) ? $json['photos'][$sc-1]['typeId'] : false;
	$pic_id = isset($json['photos'][$sc-1]['id']) ? $json['photos'][$sc-1]['id'] : false;
	if(!$sc_id) {
    header('Content-Type: application/json');	
	$json_data = array('error'=>true, 'error_message'=>'Error loading image');
	echo json_encode($json_data);
	exit;
	}
	
    $image_path = dirname(__file__)."/images/".$id."_".$sc_id.".jpg";
    if(file_exists($image_path) && !is_valid_jpeg($image_path)){
        @unlink($image_path);
    }

	if(!file_exists($image_path)){
		$download_ok = false;
        for($attempt = 0; $attempt < 2; $attempt++){
            $pic_content = fetch_photo_content($pic_id);
            if(empty($pic_content)){
                if($attempt == 0){
                    $fresh_place = load_place_data_from_mos($id);
                    if($fresh_place && isset($fresh_place['photos'][$sc-1]['id']) && isset($fresh_place['photos'][$sc-1]['typeId'])){
                        $json = $fresh_place;
                        @file_put_contents(dirname(__file__)."/json/".$id.".json", json_encode($json));
                        $sc_id = intval($fresh_place['photos'][$sc-1]['typeId']);
                        $pic_id = intval($fresh_place['photos'][$sc-1]['id']);
                        $image_path = dirname(__file__)."/images/".$id."_".$sc_id.".jpg";
                        if(file_exists($image_path) && !is_valid_jpeg($image_path)){
                            @unlink($image_path);
                        }
                        if(file_exists($image_path)){
                            $download_ok = true;
                            break;
                        }
                    }
                }
                continue;
            }
            if(!file_put_contents($image_path,$pic_content)){
                continue;
            }
            if(!is_valid_jpeg($image_path)){
                @unlink($image_path);
                if($attempt == 0){
                    $fresh_place = load_place_data_from_mos($id);
                    if($fresh_place && isset($fresh_place['photos'][$sc-1]['id']) && isset($fresh_place['photos'][$sc-1]['typeId'])){
                        $json = $fresh_place;
                        @file_put_contents(dirname(__file__)."/json/".$id.".json", json_encode($json));
                        $sc_id = intval($fresh_place['photos'][$sc-1]['typeId']);
                        $pic_id = intval($fresh_place['photos'][$sc-1]['id']);
                        $image_path = dirname(__file__)."/images/".$id."_".$sc_id.".jpg";
                    }
                }
                continue;
            }
            $download_ok = true;
            break;
        }
        if(!$download_ok && !file_exists($image_path)){
            header('Content-Type: application/json');
            $json_data = array('error'=>true, 'error_message'=>'Error loading image');
            echo json_encode($json_data);
            exit;
        }
	}
	if(!isset($_GET['prev'])){
		Header("Location: /cemetery_data/images/".$id."_".$sc_id.".jpg");
	}
	else {
		$image = new SimpleImage();
		$image->load($image_path);
		if($image->getWidth() > 1){
			$image->resizeToWidth2(236);
			header("Content-Type: image/jpeg");
			$image->output();
		}
	}
	
	/*
	Array
(
    [auctionCost] => 52032.29
    [caption] => РЎРџ/004/1.3.65/0043
    [forAuction] => 1
    [id] => 1414644
    [isPlaceLoading] => 
    [sellingCost] => 104064.58
    [fetchError] => 
    [photos] => Array
        (
            [0] => Array
                (
                    [id] => 2378863
                    [typeId] => 1
                )

            [1] => Array
                (
                    [id] => 2378862
                    [typeId] => 2
                )

            [2] => Array
                (
                    [id] => 2378864
                    [typeId] => 3
                )

        )

    [auctionLink] => https://www.roseltorg.ru/trade/view/?id=COM06082100287
    [quarterCaption] => 1.3
    [sizeX] => 110
    [sizeY] => 80
    [cemeteryId] => 4
    [hillsCount] => 1
    [intermentTypeId] => 2
    [lat] => 55.566959269428
    [lon] => 37.145919691294
    [type] => GET_PLACE_SUCCESS
)
	*/

?>