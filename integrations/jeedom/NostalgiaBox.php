<?php
/** Client PHP 7.4+ pour un bloc code Jeedom. Pas d'URL ou de commande libre. */
final class NostalgiaBox {
    private $api;
    private $token;

    public function __construct(string $token, string $address = '127.0.0.1', int $port = 8443) {
        if (!filter_var($address, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4) || $port < 1 || $port > 65535) {
            throw new InvalidArgumentException('Adresse IPv4 ou port incorrect.');
        }
        $this->api = 'https://'.$address.':'.$port.'/api/';
        $token = trim($token);
        if (!preg_match('/\A[a-f0-9]{64}\z/', $token)) {
            throw new InvalidArgumentException('Clé Jeedom invalide.');
        }
        $this->token = $token;
    }

    public static function payload(string $action, ?int $value = null): array {
        if (in_array($action, ['mute','standby','info','up','down','last'], true) && $value === null) {
            return ['action'=>$action];
        }
        if ($value !== null && $value >= 0 && (($action === 'channel' && $value <= 999) ||
            ($action === 'volume' && $value <= 100))) {
            return ['action'=>$action, 'value'=>$value];
        }
        throw new InvalidArgumentException('Action ou paramètre invalide.');
    }

    public function state(): array {
        return $this->call(null);
    }
    public function command(string $action, ?int $value = null): array {
        return $this->call(self::payload($action,$value));
    }
    private function call(?array $data): array {
        $ch = curl_init($this->api . ($data === null ? 'state':'command'));
        if (!$ch) { throw new RuntimeException('cURL indisponible'); }
        try {
            $options = [CURLOPT_RETURNTRANSFER=>true, CURLOPT_FOLLOWLOCATION=>false,
                CURLOPT_PROXY=>'', CURLOPT_CONNECTTIMEOUT=>3, CURLOPT_TIMEOUT=>6,
                CURLOPT_SSL_VERIFYPEER=>true, CURLOPT_SSL_VERIFYHOST=>2,
                CURLOPT_CAINFO=>__DIR__.'/NostalgiaBox.crt',
                CURLOPT_HTTPHEADER=>['Authorization: Bearer '.$this->token,'Content-Type: application/json']];
            if ($data !== null) {
                $options[CURLOPT_POST]=true;
                $options[CURLOPT_POSTFIELDS]=json_encode($data,JSON_THROW_ON_ERROR);
            }
            if (!curl_setopt_array($ch,$options)) { throw new RuntimeException('Erreur de configuration TLS'); }
            $raw = curl_exec($ch);
            $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
            if (!is_string($raw) || $code !== 200) {
                throw new RuntimeException('Réponse non confirmée (HTTP '.(int)$code.', cURL '.curl_errno($ch).'). Relire l’état avant de réessayer.');
            }
            $result=json_decode($raw,true,32,JSON_THROW_ON_ERROR);
            if (!is_array($result) || !isset($result['channel'],$result['volume'],$result['status'])) {
                throw new RuntimeException('État incomplet.');
            }
            return $result;
        } finally {
            if (PHP_VERSION_ID < 80000) {curl_close($ch);}
        }
    }
}