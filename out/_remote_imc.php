<?php
//error_reporting(0);
/*
* File: SimpleImage.php
* Author: Simon Jarvis
* Copyright: 2006 Simon Jarvis
* Date: 08/11/06
* Link: http://www.white-hat-web-design.co.uk/articles/php-image-resizing.php
*
* This program is free software; you can redistribute it and/or
* modify it under the terms of the GNU General Public License
* as published by the Free Software Foundation; either version 2
* of the License, or (at your option) any later version.
*
* This program is distributed in the hope that it will be useful,
* but WITHOUT ANY WARRANTY; without even the implied warranty of
* MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
* GNU General Public License for more details:
* http://www.gnu.org/licenses/gpl.html
*
*/

function imagettftextoutline($im,$size,$angle,$x,$y,$col,
            $outlinecol,$fontfile,$text,$width) {

    for ($xc=$x-abs($width);$xc<=$x+abs($width);$xc++) {

        for ($yc=$y-abs($width);$yc<=$y+abs($width);$yc++) {

            $text1 = imagettftext($im,$size,$angle,$xc,$yc,$outlinecol,$fontfile,$text);
        }
    }

    $text2 = imagettftext($im,$size,$angle,$x,$y,$col,$fontfile,$text);
}





class SimpleImage {

   var $image;
   var $image_type;
   var $text;

   function load($filename,$text=false) {
      $image_info = getimagesize($filename);
      $this->text = $text;
      $this->image_type = $image_info[2];
      if( $this->image_type == IMAGETYPE_JPEG ) {
         $this->image = imagecreatefromjpeg($filename);
      } elseif( $this->image_type == IMAGETYPE_GIF ) {
         $this->image = imagecreatefromgif($filename);
      } elseif( $this->image_type == IMAGETYPE_PNG ) {
         $this->image = imagecreatefrompng($filename);
      }
   }
   function save($filename, $image_type=IMAGETYPE_JPEG, $compression=75, $permissions=null) {
      if( $image_type == IMAGETYPE_JPEG ) {
         imagejpeg($this->image,$filename,$compression);
      } elseif( $image_type == IMAGETYPE_GIF ) {
         imagegif($this->image,$filename);
      } elseif( $image_type == IMAGETYPE_PNG ) {
         imagepng($this->image,$filename);
      }
      if( $permissions != null) {
         chmod($filename,$permissions);
      }
   }
   function output($image_type=IMAGETYPE_JPEG) {
      if( $image_type == IMAGETYPE_JPEG ) {
         imagejpeg($this->image);
      } elseif( $image_type == IMAGETYPE_GIF ) {
         imagegif($this->image);
      } elseif( $image_type == IMAGETYPE_PNG ) {
         imagepng($this->image);
      }
   }
   function getWidth() {
      return imagesx($this->image);
   }
   function getHeight() {
      return imagesy($this->image);
   }
   function resizeToHeight($height) {
      $ratio = $height / $this->getHeight();
      $width = $this->getWidth() * $ratio;
      $this->resize($width,$height);
   }
   function resizeToWidth($width) {
      $ratio = $width / $this->getWidth();
      $height = $this->getheight() * $ratio;
      $this->resize($width,$height);

   }
   
   function resizeToWidth2($width) {
      $ratio = $width / $this->getWidth();
      $height = $this->getheight() * $ratio;
      $this->resize2($width,$height);

   }
   function scale($scale) {
      $width = $this->getWidth() * $scale/100;
      $height = $this->getheight() * $scale/100;
      $this->resize($width,$height);
   }
   function resize($width,$height) {
      //$new_image = imagecreatetruecolor($width, $height);

$crop = true;
  $zoom = false;
$k = $crop ? min($this->getHeight()/$height, $this->getWidth()/$width) : max($this->getHeight()/$height, $this->getWidth()/$width);
  $k = !$zoom && $k < 1 ? 1 : $k;

  $xDiff = $this->getWidth()/$k - $width > 0 ? $this->getWidth()/$k - $width : 0;
  $yDiff = $this->getHeight()/$k - $height > 0 ? $this->getHeight()/$k - $height: 0;
  $new_image = imagecreatetruecolor($this->getWidth()/$k-$xDiff, $this->getHeight()/$k-$yDiff);
  $col = imagecolorallocate($new_image,55, 115, 164);
$wh = imagecolorallocate($new_image,255,255,255);
$red = imagecolorallocate($new_image,55, 115, 164);
//imagecopyresampled($dst, $src, 0, 0, $xDiff/2*$k, $yDiff/2*$k, $srcWidth/$k-$xDiff, $srcHeight/$k-$yDiff, $srcWidth-$xDiff*$k, $srcHeight-$yDiff*$k);

      imagecopyresampled($new_image, $this->image, 0, 0, $xDiff/2*$k, $yDiff/2*$k, $width, $height, $this->getWidth()-$xDiff*$k, $this->getHeight()-$yDiff*$k);


      //imagecopyresampled($new_image, $this->image, 0, 0, 0, 0, $width, $height, $this->getWidth(), $this->getHeight());
if($this->text){
if(!file_exists(dirname(__FILE__).'/mark.png')){


imagettftextoutline($new_image,8,0,3,$height-5,$red,$wh,dirname(__file__).'/fonts/arialbd.ttf',strtoupper($this->text),1);
}
else {$wm = true;}
}
      ImageRectangle($new_image, 0, $height-1, $width-1, 0, $col);
      if($wm == true){
      $watim = imagecreatefrompng(dirname(__FILE__).'/mark.png');
      $img_wt_ar=GetImageSize(dirname(__FILE__).'/mark.png');
      $t = ImageCopy($new_image,$watim,1,($height-$img_wt_ar[1])-1,
0,0,$img_wt_ar[0],$img_wt_ar[1]);
      }
      $this->image = $new_image;
   }
   
   function resize2($width,$height) {
$new_image = imagecreatetruecolor($width,$height);
  $col = imagecolorallocate($new_image,55, 115, 164);
$wh = imagecolorallocate($new_image,255,255,255);
$red = imagecolorallocate($new_image,55, 115, 164);
//imagecopyresampled($dst, $src, 0, 0, $xDiff/2*$k, $yDiff/2*$k, $srcWidth/$k-$xDiff, $srcHeight/$k-$yDiff, $srcWidth-$xDiff*$k, $srcHeight-$yDiff*$k);

      //imagecopyresampled($new_image, $this->image, 0, 0, $xDiff/2*$k, $yDiff/2*$k, $width, $height, $this->getWidth()-$xDiff*$k, $this->getHeight()-$yDiff*$k);


      imagecopyresampled($new_image, $this->image, 0, 0, 0, 0, $width, $height, $this->getWidth(), $this->getHeight());
if($this->text){
if(!file_exists(dirname(__FILE__).'/mark.png')){


imagettftextoutline($new_image,8,0,3,$height-5,$red,$wh,dirname(__file__).'/fonts/arialbd.ttf',strtoupper($this->text),1);
}
else {$wm = true;}
}
      //ImageRectangle($new_image, 0, $height-1, $width-1, 0, $col);
      if($wm == true){
      $watim = imagecreatefrompng(dirname(__FILE__).'/mark.png');
      $img_wt_ar=GetImageSize(dirname(__FILE__).'/mark.png');
      $t = ImageCopy($new_image,$watim,1,($height-$img_wt_ar[1])-1,
0,0,$img_wt_ar[0],$img_wt_ar[1]);
      }
      $this->image = $new_image;
   }
   
}
?>
