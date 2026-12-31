<?php
require __DIR__.'/NostalgiaBox.php';
foreach ([['volume',101],['volume',-1],['channel',-5],['poweroff',null],['up',2],['settings',null],['mute',0]] as [$act,$v]) {
    try { NostalgiaBox::payload($act,$v); exit(3); } catch (InvalidArgumentException $e) {}
}
assert(NostalgiaBox::payload('volume',15)===['action'=>'volume','value'=>15]);
assert(NostalgiaBox::payload('info',null)===['action'=>'info']);
assert(NostalgiaBox::payload('channel',3)===['action'=>'channel','value'=>3]);
try { new NostalgiaBox('not-a-key');exit(4); }catch(InvalidArgumentException $e){}
foreach (['127.0.0.1/xx','https://server','invalid','::1'] as $s) {
    try { new NostalgiaBox(str_repeat('0',64),$s);exit(5); }catch(InvalidArgumentException $e){}
}
$box = new NostalgiaBox(str_repeat('1',64),'127.0.0.1',8443);
print "Jeedom validation OK\n";