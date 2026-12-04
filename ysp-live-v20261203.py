from __future__ import annotations 
import argparse 
import atexit 
import base64 
import binascii 
import collections 
import concurrent .futures 
import contextlib 
import dataclasses 
import datetime 
import gzip 
import hashlib 
import hmac as _hmac 
import http .client 
import http .cookiejar 
from http .server import BaseHTTPRequestHandler ,ThreadingHTTPServer 
import io 
import ipaddress
import itertools
import json 
import math 
import os 
import random 
import re 
import secrets 
import select 
import shutil 
import signal 
import socket 
import ssl 
import struct 
import sys 
import threading 
import time 
import urllib .error 
import urllib .parse 
import urllib .request 
import uuid 
from collections import deque 
_ORIG_URLOPEN =urllib .request .urlopen 
loopback_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_live_request_seq = itertools.count(1)
__version__ = '20261203'
AUTHOR_COMMUNITY ='https://t.me/garysclub'
AUTHOR_CHANNEL ='https://t.me/garysclubchannel'
AUTHOR_NOTICE =f'''📢 首发地址
社区：Gary's Club ({AUTHOR_COMMUNITY})
频道：Gary's Club Channel ({AUTHOR_CHANNEL})
⚠️ 其他任何分发渠道均非作者本人！'''
AK ='9f5c54c4ed0e50109b800f7e28fec205'
RSA_PUBLIC_KEY_B64 ='MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAkKeLy4ywWLSnBkwRyqYgF3HMIj05V5uuh5HjyEsZOWnu1NHu3jPQv3sr32wwQNYv5qapsNXmNgLUDHtgHZxqPQAYXltjSRc0qhcD286t62wOIHId8zXS3s1Jy4rgU4qjQWzI9rp/1sE0pMsmwTaJa4zuJ5iz8VwF8Av5oJ1k+HxY+/HLnjNlW1hmWLpuDYmkZYuAoTHa1VGeHQh9FEKI8ZcL3GTQphShUoC+Kg3P1hGUVTtCYapmzPS5lkAdwebuzwvTCfGiTErYZCnPBUSeV7BVlgjtLYIi29KvF0a8FHsJMfe/UdHcyW/RihsIYOtDQcRRpFGXyPXbVrzFJse24QIDAQAB'
CLOUD_GET_URL ='https://ytpcloudws.cctv.cn/cloudps/wssapi/device/v2/get'
CLOUD_REGISTER_URL ='https://ytpcloudws.cctv.cn/cloudps/wssapi/device/v2/register'
APP_START_URL ='https://ytpaddr.cctv.cn/gsnw/api/app/start/v1/01'
DRM_CONFIG_URL ='https://ytpaddr.cctv.cn/gsnw/drm/config/obtain/v1'
VERSION_CONFIG_URL ='https://ytpaddr.cctv.cn/gsnw/version/config/obtain/v1'
DICTIONARY_URL ='https://ytpaddr.cctv.cn/gsnw/player/dictionary/obtain/v1'
INDEX_URL ='https://ytpaddr.cctv.cn/gsnw/api/index/v1/01'
REPORT_SINGLE_URL ='https://ytpdata.cctv.cn/das/app/data/message/single'
COLLECT_REPORT_URL ='https://collect.cctv.cn/cctvmobileinf/rest/cctv/receive/new/app'
LIVE_V1_01_URL ='https://ytpaddr.cctv.cn/gsnw/api/live/v1/01'
LIVE_V1_02_URL ='https://ytpaddr.cctv.cn/gsnw/api/live/v1/02'
VDN_GETSTREAM_URL ='https://ytpvdn.cctv.cn/cctvmobileinf/rest/cctv/videoliveUrl/getstream'
DEFAULT_LIVE_USER_ID ='BAEBFF2B-C516-4F34-ABC0-A824A6461CBD'
DEFAULT_DEVICE_NAME ='央视频电视投屏助手'
VDN_APP_NAME ='央视频电视投屏助手'
REPORT_APP_KEY ='1178c84d-4818-44ff-b415-02106e87e144'
COLLECT_SDK_VERSION ='1.0.0'
DEFAULT_PAGE_NAME ='com.cctv.tv.mvp.ui.activity.MainActivity'
DEFAULT_ACCEPT_LANGUAGE ='zh-CN,zh;q=0.8'
RESULT_OK =0 
RESULT_NEEDS_REGISTER =601 
RESULT_GET_MISSING_OR_INVALID =2 
RESULT_REGISTERED_ELSEWHERE =694 
RESULT_REGISTER_RETRY_LATER =695 
_SBOX =(99 ,124 ,119 ,123 ,242 ,107 ,111 ,197 ,48 ,1 ,103 ,43 ,254 ,215 ,171 ,118 ,202 ,130 ,201 ,125 ,250 ,89 ,71 ,240 ,173 ,212 ,162 ,175 ,156 ,164 ,114 ,192 ,183 ,253 ,147 ,38 ,54 ,63 ,247 ,204 ,52 ,165 ,229 ,241 ,113 ,216 ,49 ,21 ,4 ,199 ,35 ,195 ,24 ,150 ,5 ,154 ,7 ,18 ,128 ,226 ,235 ,39 ,178 ,117 ,9 ,131 ,44 ,26 ,27 ,110 ,90 ,160 ,82 ,59 ,214 ,179 ,41 ,227 ,47 ,132 ,83 ,209 ,0 ,237 ,32 ,252 ,177 ,91 ,106 ,203 ,190 ,57 ,74 ,76 ,88 ,207 ,208 ,239 ,170 ,251 ,67 ,77 ,51 ,133 ,69 ,249 ,2 ,127 ,80 ,60 ,159 ,168 ,81 ,163 ,64 ,143 ,146 ,157 ,56 ,245 ,188 ,182 ,218 ,33 ,16 ,255 ,243 ,210 ,205 ,12 ,19 ,236 ,95 ,151 ,68 ,23 ,196 ,167 ,126 ,61 ,100 ,93 ,25 ,115 ,96 ,129 ,79 ,220 ,34 ,42 ,144 ,136 ,70 ,238 ,184 ,20 ,222 ,94 ,11 ,219 ,224 ,50 ,58 ,10 ,73 ,6 ,36 ,92 ,194 ,211 ,172 ,98 ,145 ,149 ,228 ,121 ,231 ,200 ,55 ,109 ,141 ,213 ,78 ,169 ,108 ,86 ,244 ,234 ,101 ,122 ,174 ,8 ,186 ,120 ,37 ,46 ,28 ,166 ,180 ,198 ,232 ,221 ,116 ,31 ,75 ,189 ,139 ,138 ,112 ,62 ,181 ,102 ,72 ,3 ,246 ,14 ,97 ,53 ,87 ,185 ,134 ,193 ,29 ,158 ,225 ,248 ,152 ,17 ,105 ,217 ,142 ,148 ,155 ,30 ,135 ,233 ,206 ,85 ,40 ,223 ,140 ,161 ,137 ,13 ,191 ,230 ,66 ,104 ,65 ,153 ,45 ,15 ,176 ,84 ,187 ,22 )
_RCON =(1 ,2 ,4 ,8 ,16 ,32 ,64 ,128 ,27 ,54 )
def _xtime (a :int )->int :
    return (a <<1 ^283 )&255 if a &128 else a <<1 &255 
def _aes256_key_schedule (key :bytes ):
    assert len (key )==32 
    w =[int .from_bytes (key [i :i +4 ],'big')for i in range (0 ,32 ,4 )]
    for i in range (8 ,60 ):
        temp =w [i -1 ]
        if i %8 ==0 :
            temp =_SBOX [temp >>16 &255 ]<<24 |_SBOX [temp >>8 &255 ]<<16 |_SBOX [temp &255 ]<<8 |_SBOX [temp >>24 &255 ]
            temp ^=_RCON [i //8 -1 ]<<24 
        elif i %8 ==4 :
            temp =_SBOX [temp >>24 &255 ]<<24 |_SBOX [temp >>16 &255 ]<<16 |_SBOX [temp >>8 &255 ]<<8 |_SBOX [temp &255 ]
        w .append (w [i -8 ]^temp )
    return [b''.join ((word .to_bytes (4 ,'big')for word in w [i :i +4 ]))for i in range (0 ,60 ,4 )]
def _add_round_key (state ,rk :bytes ):
    for i in range (16 ):
        state [i ]^=rk [i ]
def _sub_bytes (state ):
    for i in range (16 ):
        state [i ]=_SBOX [state [i ]]
def _shift_rows (s ):
    s [1 ],s [5 ],s [9 ],s [13 ]=(s [5 ],s [9 ],s [13 ],s [1 ])
    s [2 ],s [6 ],s [10 ],s [14 ]=(s [10 ],s [14 ],s [2 ],s [6 ])
    s [3 ],s [7 ],s [11 ],s [15 ]=(s [15 ],s [3 ],s [7 ],s [11 ])
def _mix_columns (s ):
    for c in range (4 ):
        a0 ,a1 ,a2 ,a3 =(s [4 *c ],s [4 *c +1 ],s [4 *c +2 ],s [4 *c +3 ])
        s [4 *c ]=_xtime (a0 )^(_xtime (a1 )^a1 )^a2 ^a3 
        s [4 *c +1 ]=a0 ^_xtime (a1 )^(_xtime (a2 )^a2 )^a3 
        s [4 *c +2 ]=a0 ^a1 ^_xtime (a2 )^(_xtime (a3 )^a3 )
        s [4 *c +3 ]=_xtime (a0 )^a0 ^a1 ^a2 ^_xtime (a3 )
def _aes256_encrypt_block_rk (rk :list ,block :bytes )->bytes :
    s =bytearray (block )
    _add_round_key (s ,rk [0 ])
    for rnd in range (1 ,14 ):
        _sub_bytes (s )
        _shift_rows (s )
        _mix_columns (s )
        _add_round_key (s ,rk [rnd ])
    _sub_bytes (s )
    _shift_rows (s )
    _add_round_key (s ,rk [14 ])
    return bytes (s )
def aes256_encrypt_block (key :bytes ,block :bytes )->bytes :
    return _aes256_encrypt_block_rk (_aes256_key_schedule (key ),block )
def _gf_mult (x :int ,y :int )->int :
    r =299076299051606071403356588563077529600 
    z =0 
    v =y 
    for _ in range (128 ):
        if x &170141183460469231731687303715884105728 :
            z ^=v 
        if v &1 :
            v =v >>1 ^r 
        else :
            v >>=1 
        x =x <<1 &340282366920938463463374607431768211455 
    return z 
def _ghash (h :int ,aad :bytes ,ct :bytes )->int :
    x =0 
    def _blocks (data :bytes ):
        for i in range (0 ,len (data ),16 ):
            blk =data [i :i +16 ]
            if len (blk )<16 :
                blk =blk +b'\x00'*(16 -len (blk ))
            yield int .from_bytes (blk ,'big')
    for b in _blocks (aad ):
        x =_gf_mult (x ^b ,h )
    for b in _blocks (ct ):
        x =_gf_mult (x ^b ,h )
    lens =len (aad )*8 <<64 |len (ct )*8 
    x =_gf_mult (x ^lens ,h )
    return x 
def _inc32 (block :bytes )->bytes :
    ctr =int .from_bytes (block [12 :],'big')
    return block [:12 ]+(ctr +1 &4294967295 ).to_bytes (4 ,'big')
def _gctr_rk (rk :list ,icb :bytes ,data :bytes )->bytes :
    out =bytearray ()
    cb =icb 
    for i in range (0 ,len (data ),16 ):
        ks =_aes256_encrypt_block_rk (rk ,cb )
        chunk =data [i :i +16 ]
        out +=bytes ((a ^b for a ,b in zip (chunk ,ks )))
        cb =_inc32 (cb )
    return bytes (out )
def _gctr (key :bytes ,icb :bytes ,data :bytes )->bytes :
    return _gctr_rk (_aes256_key_schedule (key ),icb ,data )
def aes_gcm_encrypt (key :bytes ,nonce :bytes ,plaintext :bytes ,aad :bytes =b'')->bytes :
    assert len (key )==32 and len (nonce )==12 
    rk =_aes256_key_schedule (key )
    h =int .from_bytes (_aes256_encrypt_block_rk (rk ,b'\x00'*16 ),'big')
    j0 =nonce +b'\x00\x00\x00\x01'
    ct =_gctr_rk (rk ,_inc32 (j0 ),plaintext )
    s =_ghash (h ,aad ,ct ).to_bytes (16 ,'big')
    tag =bytes ((a ^b for a ,b in zip (_aes256_encrypt_block_rk (rk ,j0 ),s )))
    return ct +tag 
def aes_gcm_decrypt (key :bytes ,nonce :bytes ,ct_and_tag :bytes ,aad :bytes =b'')->bytes :
    if len (ct_and_tag )<16 :
        raise ValueError ('AES-GCM payload too short')
    ct ,tag =(ct_and_tag [:-16 ],ct_and_tag [-16 :])
    rk =_aes256_key_schedule (key )
    h =int .from_bytes (_aes256_encrypt_block_rk (rk ,b'\x00'*16 ),'big')
    j0 =nonce +b'\x00\x00\x00\x01'
    s =_ghash (h ,aad ,ct ).to_bytes (16 ,'big')
    expect =bytes ((a ^b for a ,b in zip (_aes256_encrypt_block_rk (rk ,j0 ),s )))
    if not _hmac .compare_digest (tag ,expect ):
        raise ValueError ('AES-GCM decrypt failed')
    return _gctr_rk (rk ,_inc32 (j0 ),ct )
def _mgf1_sha256 (seed :bytes ,length :int )->bytes :
    out =bytearray ()
    counter =0 
    while len (out )<length :
        out +=hashlib .sha256 (seed +counter .to_bytes (4 ,'big')).digest ()
        counter +=1 
    return bytes (out [:length ])
def _oaep_encode_sha256 (message :bytes ,k :int ,seed :bytes )->bytes :
    hlen =32 
    if len (message )>k -2 *hlen -2 :
        raise ValueError ('OAEP message too long')
    lhash =hashlib .sha256 (b'').digest ()
    ps =b'\x00'*(k -len (message )-2 *hlen -2 )
    db =lhash +ps +b'\x01'+message 
    db_mask =_mgf1_sha256 (seed ,k -hlen -1 )
    masked_db =bytes ((a ^b for a ,b in zip (db ,db_mask )))
    seed_mask =_mgf1_sha256 (masked_db ,hlen )
    masked_seed =bytes ((a ^b for a ,b in zip (seed ,seed_mask )))
    return b'\x00'+masked_seed +masked_db 
def _der_read_tlv (der :bytes ,pos :int ):
    assert der [pos ]==48 ,'expected SEQUENCE'
    pos +=1 
    ln ,pos =_der_read_len (der ,pos )
    end =pos +ln 
    items =[]
    while pos <end :
        tag =der [pos ]
        pos +=1 
        ln2 ,pos =_der_read_len (der ,pos )
        items .append ((tag ,der [pos :pos +ln2 ]))
        pos +=ln2 
    return items 
def _der_read_len (der :bytes ,pos :int ):
    first =der [pos ]
    pos +=1 
    if first &128 ==0 :
        return (first ,pos )
    n =first &127 
    return (int .from_bytes (der [pos :pos +n ],'big'),pos +n )
def _der_read_int (raw :bytes )->int :
    return int .from_bytes (raw ,'big')
def parse_spki_rsa_pubkey (der :bytes ):
    outer =_der_read_tlv (der ,0 )
    bitstring =outer [1 ][1 ]
    assert bitstring [0 ]==0 
    inner =_der_read_tlv (bitstring [1 :],0 )
    n =_der_read_int (inner [0 ][1 ])
    e =_der_read_int (inner [1 ][1 ])
    return (n ,e )
def rsa_oaep_sha256_encrypt (der :bytes ,message :bytes ,seed :bytes )->bytes :
    n ,e =parse_spki_rsa_pubkey (der )
    k =(n .bit_length ()+7 )//8 
    em =_oaep_encode_sha256 (message ,k ,seed )
    m =int .from_bytes (em ,'big')
    c =pow (m ,e ,n )
    return c .to_bytes (k ,'big')
class YsptpError (Exception ):
    pass 
def now_f64 ()->float :
    return time .time ()
def current_time_ms ()->int :
    return int (now_f64 ()*1000.0 )
def rust_round (x :float )->float :
    return math .floor (x +0.5 )
def sha1_upper (value :str )->str :
    return hashlib .sha1 (value .encode ('utf-8')).hexdigest ().upper ()
def sha256_hex (value :str )->str :
    return hashlib .sha256 (value .encode ('utf-8')).hexdigest ()
def md5_hex (value :str )->str :
    return hashlib .md5 (value .encode ('utf-8')).hexdigest ()
global_log_ring =collections .deque (maxlen =120 )
_log_lock =threading .Lock ()
_last_log_times ={}
def log (msg ,min_interval =0.0 ):
    now =time .time ()
    clean_msg =str (msg ).strip ()
    if not clean_msg :
        return 
    with _log_lock :
        interval =min_interval if min_interval >0.0 else 1.5 
        last_t =_last_log_times .get (clean_msg ,0.0 )
        if now -last_t <interval :
            return 
        _last_log_times [clean_msg ]=now 
        if len (_last_log_times )>600 :
            _last_log_times .clear ()
        line ='[%s] %s'%(time .strftime ('%H:%M:%S'),clean_msg )
        global_log_ring .append (line )
    print (line ,flush =True )
def java_string_hashcode (value :str )->int :
    h =0 
    for ch in value :
        h =h *31 +ord (ch )&4294967295 
    return h -4294967296 if h &2147483648 else h 
def java_uuid_from_hashes (msb_hash :int ,lsb_hash :int )->str :
    msb =msb_hash &18446744073709551615 
    lsb =lsb_hash &18446744073709551615 
    return f'{msb <<64 |lsb :032x}'
def native_day0_ms (now_s :int )->int :
    return 86400000 *((now_s +28800 )//86400 )-28800000 
def compute_fingerprint (x_uid :str ,now_ms :int ):
    day0_ms =native_day0_ms (now_ms //1000 )
    first =sha256_hex (f'{AK }{x_uid }{now_ms }{day0_ms }')
    return (sha256_hex (first ),now_ms ,day0_ms )
def random_hex_string (length :int )->str :
    return ''.join ((secrets .choice ('0123456789abcdef')for _ in range (length )))
def random_mac_address ()->str :
    raw =bytearray (secrets .token_bytes (6 ))
    raw [0 ]=(raw [0 ]|2 )&254 
    return ':'.join ((f'{b :02x}'for b in raw ))
def sanitize_profile_id (value :str )->str :
    out =[]
    last_underscore =False 
    for ch in value :
        if ch .isascii ()and ch .isalnum ():
            out .append (ch .lower ())
            last_underscore =False 
        elif not last_underscore :
            out .append ('_')
            last_underscore =True 
    return ''.join (out ).strip ('_')
def resolution_from_screen_param (screen_param :str )->str :
    parts =screen_param .split ('-')
    if len (parts )>=2 and parts [0 ]and parts [1 ]:
        return f'{parts [0 ]}*{parts [1 ]}'
    return '3840*2160'
def channels ():
    return [('cctv1','Live1717729995180256'),('cctv2','Live1718261577870260'),('cctv3','Live1718261955077261'),('cctv4','Live1718276148119264'),('cctv5','Live1719474204987287'),('cctv5p','Live1719473996025286'),('cctv7','Live1718276412224269'),('cctv8','Live1718276458899270'),('cctv9','Live1718276503187272'),('cctv10','Live1718276550002273'),('cctv11','Live1718276603690275'),('cctv12','Live1718276623932276'),('cctv13','Live1718276575708274'),('cctv14','Live1718276498748271'),('cctv15','Live1718276319614267'),('cctv16','Live1718276256572265'),('cctv17','Live1718276138318263'),('cctv4k','Live1767871224782105'),('cctv8k','Live1688400593818102'),('cctv164k','Live1704966749996185'),('cgtn','Live1719392219423280'),('cgtnfr','Live1719392670442283'),('cgtnru','Live1719392779653284'),('cgtnar','Live1719392885692285'),('cgtnes','Live1719392560433282'),('cgtndoc','Live1719392360336281')]
def channel_by_name (name :str ):
    for c ,live_id in channels ():
        if c ==name :
            return live_id 
    return None 
def has_http_400 (lower :str )->bool :
    return 'http 400'in lower or 'status=400'in lower 
def is_session_core_http_400 (lower :str )->bool :
    return has_http_400 (lower )and any ((needle in lower for needle in ('app/start','live/v1/01','live/v1/02','vdn','heartbeat')))
def is_control_plane_http_400 (lower :str )->bool :
    return has_http_400 (lower )and any ((needle in lower for needle in ('app/start','dictionary','app event','page event','cloud_get','cloud get','cloud_register','cloud register','device info','heartbeat','index','drm config','version config','live/v1/01','live/v1/02','vdn','collect report')))
def is_session_invalidating_error (message :str )->bool :
    lower =message .lower ()
    return 'app/start'in lower or 'decrypt'in lower or 'session_key'in lower or ('missing encrypted session key'in lower )or is_session_core_http_400 (lower )or ('live/v1/01 http 400'in lower )or ('live/v1/01 http 401'in lower )or ('live/v1/01 http 403'in lower )or ('live/v1/02 http 400'in lower )or ('live/v1/02 http 401'in lower )or ('live/v1/02 http 403'in lower )or ('vdn http 400'in lower )or ('vdn http 401'in lower )or ('vdn http 403'in lower )or ('内部错误'in lower )or ('no usable url'in lower )or ('missing videos'in lower )
def is_identity_recoverable_error (message :str )->bool :
    lower =message .lower ()
    return is_session_invalidating_error (message )or is_control_plane_http_400 (lower )or 'upstream m3u8 http 400'in lower or ('upstream m3u8 http 401'in lower )or ('upstream m3u8 http 403'in lower )or ('upstream m3u8 http 404'in lower )or ('playlist response missing'in lower )or ('invalid playlist status'in lower )or ('connection reset'in lower )or ('connection refused'in lower )or ('operation timed out'in lower )or ('timed out'in lower )or ('network is unreachable'in lower )or ('nodename nor servname'in lower )or ('failed to lookup address'in lower )
def normalize_channel (raw :str )->str :
    key =raw .strip ().strip ('/').lower ()
    if key .endswith ('.m3u8'):
        key =key [:-len ('.m3u8')]
    if key in ('cctv16-4k','cctv16_4k','cctv16/4k','cctv16(4k)'):
        return 'cctv164k'
    return key 
TRUE_4K_CHANNELS ={'cctv4k','cctv8k','cctv164k'}
@dataclasses .dataclass 
class DeviceProfile :
    android_id :str =''
    mac :str =''
    hardware :str =''
    board :str =''
    brand :str =''
    device :str =''
    manufacturer :str =''
    model :str =''
    product :str =''
    tags :str =''
    build_type :str =''
    user :str =''
    resolution :str =''
    display :str =''
    version_id :str =''
    host :str =''
    fingerprint :str =''
    report_model :str =''
    @classmethod 
    def from_dict (cls ,d :dict )->'DeviceProfile':
        return cls (**{f .name :str (d .get (f .name ,''))for f in dataclasses .fields (cls )})
@dataclasses .dataclass 
class DeviceState :
    schema_version :int =1 
    profile_source :str =''
    profile :DeviceProfile =dataclasses .field (default_factory =DeviceProfile )
    screen_param :str =''
    cast_model :str =''
    x_uid :str =''
    cloud_guid :str =''
    registered_at :float =0.0 
    updated_at :float =0.0 
@dataclasses .dataclass 
class Identity :
    x_uid :str =''
    x_fingerprint :str =''
    fingerprint_timestamp_ms :int =0 
    headers :dict =dataclasses .field (default_factory =dict )
@dataclasses .dataclass 
class ChannelEntry :
    channel :str =''
    live_id :str =''
    final_url :str =''
    playback_headers :dict =dataclasses .field (default_factory =dict )
    android_id :str =''
    x_uid :str =''
    rate :str =''
    rate_name :str =''
    raw_live_host :str =''
    final_host :str =''
    refreshed_at :float =0.0 
    expires_at :float =0.0 
    generation :int =0 
    last_refresh_error :str =''
    last_refresh_failed_at :float =0.0 
    session_generation :int =0 
    def fresh (self ,now :float )->bool :
        return bool (self .final_url )and now <self .expires_at 
    def stale_usable (self ,now :float ,ttl :float )->bool :
        return bool (self .final_url )and ttl >0.0 and (now <self .expires_at +ttl )
    @classmethod 
    def from_dict (cls ,d :dict )->'ChannelEntry':
        kwargs ={}
        for f in dataclasses .fields (cls ):
            v =d .get (f .name ,f .default if f .default is not dataclasses .MISSING else None )
            if f .name =='playback_headers':
                v =dict (v )if isinstance (v ,dict )else {}
            kwargs [f .name ]=v 
        return cls (**kwargs )
@dataclasses .dataclass 
class PlaylistCacheEntry :
    body :str =''
    content_type :str =''
    cached_at :float =0.0 
    expires_at :float =0.0 
    final_url :str =''
    android_id :str =''
    proxy_origin :str =''
    proxy_prefix :str =''
@dataclasses .dataclass 
class PlaylistCacheProbe :
    state :str =''
    age_ms :int |None =None 
@dataclasses .dataclass 
class AppStartResult :
    session_key :str =''
@dataclasses .dataclass 
class Live01Result :
    live_url :str =''
    rate :str =''
    rate_name :str =''
@dataclasses .dataclass 
class VdnGetStreamResult :
    final_url :str =''
    app_sign :str =''
    app_random_str :str =''
def inspect_playlist_cache (cached ,entry :ChannelEntry ,proxy_origin :str ,proxy_prefix ,now :float )->PlaylistCacheProbe :
    if cached is None :
        return PlaylistCacheProbe (state ='miss:not_found',age_ms =None )
    age_ms =int (rust_round (max (0.0 ,now -cached .cached_at )*1000.0 ))
    fresh =now <cached .expires_at 
    same_final_url =cached .final_url ==entry .final_url 
    same_android_id =cached .android_id ==entry .android_id 
    same_origin =cached .proxy_origin ==proxy_origin 
    same_prefix =cached .proxy_prefix ==(proxy_prefix or '')
    if fresh and same_final_url and same_android_id and same_origin and same_prefix :
        return PlaylistCacheProbe (state ='hit',age_ms =age_ms )
    reasons =[]
    if not fresh :
        reasons .append ('expired')
    if not same_final_url :
        reasons .append ('final_url_changed')
    if not same_android_id :
        reasons .append ('android_id_changed')
    if not same_origin :
        reasons .append ('origin_changed')
    if not same_prefix :
        reasons .append ('prefix_changed')
    if not reasons :
        reasons .append ('unknown')
    return PlaylistCacheProbe (state ='miss:'+'+'.join (reasons ),age_ms =age_ms )
DEVICE_PROFILE_POOL =[{'source':'sony_8k_pool.XR-85Z9K','brand':'Sony','manufacturer':'Sony','model':'XR-85Z9K','report_model':'XR85Z9K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_85Z9K','screen_param':'7680-4320-280','cast_model':'XR-85Z9K'},{'source':'sony_8k_pool.XR-75Z9K','brand':'Sony','manufacturer':'Sony','model':'XR-75Z9K','report_model':'XR75Z9K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_75Z9K','screen_param':'7680-4320-260','cast_model':'XR-75Z9K'},{'source':'sony_8k_pool.XR-85Z9J','brand':'Sony','manufacturer':'Sony','model':'XR-85Z9J','report_model':'XR85Z9J','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2021.XR_85Z9J','screen_param':'7680-4320-280','cast_model':'XR-85Z9J'},{'source':'sony_8k_pool.XR-75Z9J','brand':'Sony','manufacturer':'Sony','model':'XR-75Z9J','report_model':'XR75Z9J','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2021.XR_75Z9J','screen_param':'7680-4320-260','cast_model':'XR-75Z9J'},{'source':'sony_8k_pool.KD-98ZG9','brand':'Sony','manufacturer':'Sony','model':'KD-98ZG9','report_model':'KD98ZG9','hardware':'mt5893','board':'mt5893','version_id':'SONYTV.2019.KD_98ZG9','screen_param':'7680-4320-320','cast_model':'KD-98ZG9'},{'source':'sony_8k_pool.KD-85ZG9','brand':'Sony','manufacturer':'Sony','model':'KD-85ZG9','report_model':'KD85ZG9','hardware':'mt5893','board':'mt5893','version_id':'SONYTV.2019.KD_85ZG9','screen_param':'7680-4320-280','cast_model':'KD-85ZG9'},{'source':'sony_8k_pool.KD-85ZH8','brand':'Sony','manufacturer':'Sony','model':'KD-85ZH8','report_model':'KD85ZH8','hardware':'mt5893','board':'mt5893','version_id':'SONYTV.2020.KD_85ZH8','screen_param':'7680-4320-280','cast_model':'KD-85ZH8'},{'source':'sony_8k_pool.KD-75ZH8','brand':'Sony','manufacturer':'Sony','model':'KD-75ZH8','report_model':'KD75ZH8','hardware':'mt5893','board':'mt5893','version_id':'SONYTV.2020.KD_75ZH8','screen_param':'7680-4320-260','cast_model':'KD-75ZH8'},{'source':'samsung_8k_pool.QA85QN900A','brand':'Samsung','manufacturer':'Samsung','model':'QA85QN900A','report_model':'QA85QN900A','hardware':'s5e9925','board':'neo8k','version_id':'SAMSUNGTV.2021.QN900A','screen_param':'7680-4320-280','cast_model':'QA85QN900A'},{'source':'samsung_8k_pool.QA75QN900A','brand':'Samsung','manufacturer':'Samsung','model':'QA75QN900A','report_model':'QA75QN900A','hardware':'s5e9925','board':'neo8k','version_id':'SAMSUNGTV.2021.QN900A','screen_param':'7680-4320-260','cast_model':'QA75QN900A'},{'source':'samsung_8k_pool.QA85QN900B','brand':'Samsung','manufacturer':'Samsung','model':'QA85QN900B','report_model':'QA85QN900B','hardware':'s5e9925','board':'neo8k','version_id':'SAMSUNGTV.2022.QN900B','screen_param':'7680-4320-280','cast_model':'QA85QN900B'},{'source':'samsung_8k_pool.QA75QN900B','brand':'Samsung','manufacturer':'Samsung','model':'QA75QN900B','report_model':'QA75QN900B','hardware':'s5e9925','board':'neo8k','version_id':'SAMSUNGTV.2022.QN900B','screen_param':'7680-4320-260','cast_model':'QA75QN900B'},{'source':'samsung_8k_pool.QA85QN900C','brand':'Samsung','manufacturer':'Samsung','model':'QA85QN900C','report_model':'QA85QN900C','hardware':'s5e9935','board':'neo8k','version_id':'SAMSUNGTV.2023.QN900C','screen_param':'7680-4320-280','cast_model':'QA85QN900C'},{'source':'samsung_8k_pool.QA75QN900C','brand':'Samsung','manufacturer':'Samsung','model':'QA75QN900C','report_model':'QA75QN900C','hardware':'s5e9935','board':'neo8k','version_id':'SAMSUNGTV.2023.QN900C','screen_param':'7680-4320-260','cast_model':'QA75QN900C'},{'source':'samsung_8k_pool.QA85QN900D','brand':'Samsung','manufacturer':'Samsung','model':'QA85QN900D','report_model':'QA85QN900D','hardware':'s5e9945','board':'neo8k','version_id':'SAMSUNGTV.2024.QN900D','screen_param':'7680-4320-280','cast_model':'QA85QN900D'},{'source':'samsung_8k_pool.QA98QN990C','brand':'Samsung','manufacturer':'Samsung','model':'QA98QN990C','report_model':'QA98QN990C','hardware':'s5e9935','board':'neo8k','version_id':'SAMSUNGTV.2023.QN990C','screen_param':'7680-4320-320','cast_model':'QA98QN990C'},{'source':'samsung_8k_pool.QA85QN800C','brand':'Samsung','manufacturer':'Samsung','model':'QA85QN800C','report_model':'QA85QN800C','hardware':'s5e9935','board':'neo8k','version_id':'SAMSUNGTV.2023.QN800C','screen_param':'7680-4320-280','cast_model':'QA85QN800C'},{'source':'samsung_8k_pool.QA75QN800D','brand':'Samsung','manufacturer':'Samsung','model':'QA75QN800D','report_model':'QA75QN800D','hardware':'s5e9945','board':'neo8k','version_id':'SAMSUNGTV.2024.QN800D','screen_param':'7680-4320-260','cast_model':'QA75QN800D'},{'source':'lg_8k_pool.OLED88Z1PCA','brand':'LG','manufacturer':'LGE','model':'OLED88Z1PCA','report_model':'OLED88Z1PCA','hardware':'alpha9gen4','board':'lg8k','version_id':'LGTV.2021.OLED88Z1','screen_param':'7680-4320-320','cast_model':'OLED88Z1PCA'},{'source':'lg_8k_pool.OLED77Z1PCA','brand':'LG','manufacturer':'LGE','model':'OLED77Z1PCA','report_model':'OLED77Z1PCA','hardware':'alpha9gen4','board':'lg8k','version_id':'LGTV.2021.OLED77Z1','screen_param':'7680-4320-260','cast_model':'OLED77Z1PCA'},{'source':'lg_8k_pool.OLED88Z2PCA','brand':'LG','manufacturer':'LGE','model':'OLED88Z2PCA','report_model':'OLED88Z2PCA','hardware':'alpha9gen5','board':'lg8k','version_id':'LGTV.2022.OLED88Z2','screen_param':'7680-4320-320','cast_model':'OLED88Z2PCA'},{'source':'lg_8k_pool.OLED77Z2PCA','brand':'LG','manufacturer':'LGE','model':'OLED77Z2PCA','report_model':'OLED77Z2PCA','hardware':'alpha9gen5','board':'lg8k','version_id':'LGTV.2022.OLED77Z2','screen_param':'7680-4320-260','cast_model':'OLED77Z2PCA'},{'source':'lg_8k_pool.OLED88Z3PCA','brand':'LG','manufacturer':'LGE','model':'OLED88Z3PCA','report_model':'OLED88Z3PCA','hardware':'alpha9gen6','board':'lg8k','version_id':'LGTV.2023.OLED88Z3','screen_param':'7680-4320-320','cast_model':'OLED88Z3PCA'},{'source':'lg_8k_pool.OLED77Z3PCA','brand':'LG','manufacturer':'LGE','model':'OLED77Z3PCA','report_model':'OLED77Z3PCA','hardware':'alpha9gen6','board':'lg8k','version_id':'LGTV.2023.OLED77Z3','screen_param':'7680-4320-260','cast_model':'OLED77Z3PCA'},{'source':'lg_8k_pool.OLED88Z4PCA','brand':'LG','manufacturer':'LGE','model':'OLED88Z4PCA','report_model':'OLED88Z4PCA','hardware':'alpha9gen7','board':'lg8k','version_id':'LGTV.2024.OLED88Z4','screen_param':'7680-4320-320','cast_model':'OLED88Z4PCA'},{'source':'lg_8k_pool.86QNED99','brand':'LG','manufacturer':'LGE','model':'86QNED99','report_model':'86QNED99','hardware':'alpha9gen4','board':'lg8k','version_id':'LGTV.2021.86QNED99','screen_param':'7680-4320-300','cast_model':'86QNED99'},{'source':'sony_4k_pool.XR-85X95K','brand':'Sony','manufacturer':'Sony','model':'XR-85X95K','report_model':'XR85X95K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_85X95K','screen_param':'3840-2160-300','cast_model':'XR-85X95K'},{'source':'sony_4k_pool.XR-75X95K','brand':'Sony','manufacturer':'Sony','model':'XR-75X95K','report_model':'XR75X95K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_75X95K','screen_param':'3840-2160-280','cast_model':'XR-75X95K'},{'source':'sony_4k_pool.XR-65X90K','brand':'Sony','manufacturer':'Sony','model':'XR-65X90K','report_model':'XR65X90K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_65X90K','screen_param':'3840-2160-260','cast_model':'XR-65X90K'},{'source':'sony_4k_pool.XR-55X90K','brand':'Sony','manufacturer':'Sony','model':'XR-55X90K','report_model':'XR55X90K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_55X90K','screen_param':'3840-2160-240','cast_model':'XR-55X90K'},{'source':'sony_4k_pool.XR-65A95K','brand':'Sony','manufacturer':'Sony','model':'XR-65A95K','report_model':'XR65A95K','hardware':'mt5895','board':'mt5895','version_id':'SONYTV.2022.XR_65A95K','screen_param':'3840-2160-260','cast_model':'XR-65A95K'},{'source':'samsung_4k_pool.QA85QN90C','brand':'Samsung','manufacturer':'Samsung','model':'QA85QN90C','report_model':'QA85QN90C','hardware':'s5e9935','board':'neo4k','version_id':'SAMSUNGTV.2023.QN90C','screen_param':'3840-2160-300','cast_model':'QA85QN90C'},{'source':'samsung_4k_pool.QA75QN90C','brand':'Samsung','manufacturer':'Samsung','model':'QA75QN90C','report_model':'QA75QN90C','hardware':'s5e9935','board':'neo4k','version_id':'SAMSUNGTV.2023.QN90C','screen_param':'3840-2160-280','cast_model':'QA75QN90C'},{'source':'samsung_4k_pool.QA65QN90C','brand':'Samsung','manufacturer':'Samsung','model':'QA65QN90C','report_model':'QA65QN90C','hardware':'s5e9935','board':'neo4k','version_id':'SAMSUNGTV.2023.QN90C','screen_param':'3840-2160-260','cast_model':'QA65QN90C'},{'source':'samsung_4k_pool.QA55QN90C','brand':'Samsung','manufacturer':'Samsung','model':'QA55QN90C','report_model':'QA55QN90C','hardware':'s5e9935','board':'neo4k','version_id':'SAMSUNGTV.2023.QN90C','screen_param':'3840-2160-240','cast_model':'QA55QN90C'},{'source':'samsung_4k_pool.QA65S95C','brand':'Samsung','manufacturer':'Samsung','model':'QA65S95C','report_model':'QA65S95C','hardware':'s5e9935','board':'oled4k','version_id':'SAMSUNGTV.2023.S95C','screen_param':'3840-2160-260','cast_model':'QA65S95C'},{'source':'lg_4k_pool.OLED83C3PCA','brand':'LG','manufacturer':'LGE','model':'OLED83C3PCA','report_model':'OLED83C3PCA','hardware':'alpha9gen6','board':'lg4k','version_id':'LGTV.2023.OLED83C3','screen_param':'3840-2160-300','cast_model':'OLED83C3PCA'},{'source':'lg_4k_pool.OLED77C3PCA','brand':'LG','manufacturer':'LGE','model':'OLED77C3PCA','report_model':'OLED77C3PCA','hardware':'alpha9gen6','board':'lg4k','version_id':'LGTV.2023.OLED77C3','screen_param':'3840-2160-280','cast_model':'OLED77C3PCA'},{'source':'lg_4k_pool.OLED65C3PCA','brand':'LG','manufacturer':'LGE','model':'OLED65C3PCA','report_model':'OLED65C3PCA','hardware':'alpha9gen6','board':'lg4k','version_id':'LGTV.2023.OLED65C3','screen_param':'3840-2160-260','cast_model':'OLED65C3PCA'},{'source':'lg_4k_pool.OLED55C3PCA','brand':'LG','manufacturer':'LGE','model':'OLED55C3PCA','report_model':'OLED55C3PCA','hardware':'alpha9gen6','board':'lg4k','version_id':'LGTV.2023.OLED55C3','screen_param':'3840-2160-240','cast_model':'OLED55C3PCA'},{'source':'lg_4k_pool.86QNED90','brand':'LG','manufacturer':'LGE','model':'86QNED90','report_model':'86QNED90','hardware':'alpha7gen5','board':'lg4k','version_id':'LGTV.2022.86QNED90','screen_param':'3840-2160-300','cast_model':'86QNED90'},{'source':'tcl_8k_pool.85X925PRO','brand':'TCL','manufacturer':'TCL','model':'85X925 PRO','report_model':'85X925PRO','hardware':'mt9615','board':'tcl8k','version_id':'TCLTV.2021.X925PRO','screen_param':'7680-4320-280','cast_model':'85X925 PRO'},{'source':'tcl_8k_pool.75X925PRO','brand':'TCL','manufacturer':'TCL','model':'75X925 PRO','report_model':'75X925PRO','hardware':'mt9615','board':'tcl8k','version_id':'TCLTV.2021.X925PRO','screen_param':'7680-4320-260','cast_model':'75X925 PRO'},{'source':'tcl_4k_pool.85C845','brand':'TCL','manufacturer':'TCL','model':'85C845','report_model':'85C845','hardware':'mt9615','board':'tcl4k','version_id':'TCLTV.2023.C845','screen_param':'3840-2160-300','cast_model':'85C845'},{'source':'tcl_4k_pool.75C845','brand':'TCL','manufacturer':'TCL','model':'75C845','report_model':'75C845','hardware':'mt9615','board':'tcl4k','version_id':'TCLTV.2023.C845','screen_param':'3840-2160-280','cast_model':'75C845'},{'source':'tcl_4k_pool.65C845','brand':'TCL','manufacturer':'TCL','model':'65C845','report_model':'65C845','hardware':'mt9615','board':'tcl4k','version_id':'TCLTV.2023.C845','screen_param':'3840-2160-260','cast_model':'65C845'},{'source':'tcl_4k_pool.75C745','brand':'TCL','manufacturer':'TCL','model':'75C745','report_model':'75C745','hardware':'mt9615','board':'tcl4k','version_id':'TCLTV.2023.C745','screen_param':'3840-2160-280','cast_model':'75C745'},{'source':'tcl_4k_pool.65C745','brand':'TCL','manufacturer':'TCL','model':'65C745','report_model':'65C745','hardware':'mt9615','board':'tcl4k','version_id':'TCLTV.2023.C745','screen_param':'3840-2160-260','cast_model':'65C745'},{'source':'changhong_4k_pool.U65G7','brand':'CHANGHONG','manufacturer':'CHANGHONG','model':'U65G7','report_model':'U65G7','hardware':'mt9632','board':'changhong4k','version_id':'CHANGHONGTV.2022.U65G7','screen_param':'3840-2160-260','cast_model':'U65G7'},{'source':'changhong_4k_pool.U55G7','brand':'CHANGHONG','manufacturer':'CHANGHONG','model':'U55G7','report_model':'U55G7','hardware':'mt9632','board':'changhong4k','version_id':'CHANGHONGTV.2022.U55G7','screen_param':'3840-2160-240','cast_model':'U55G7'},{'source':'changhong_4k_pool.L55QCN1','brand':'CHANGHONG','manufacturer':'CHANGHONG','model':'L55QCN1','report_model':'L55QCN1','hardware':'mt9632','board':'changhong4k','version_id':'CHANGHONGTV.2021.L55QCN1','screen_param':'3840-2160-240','cast_model':'L55QCN1'},{'source':'changhong_4k_pool.U43QCN1','brand':'CHANGHONG','manufacturer':'CHANGHONG','model':'U43QCN1','report_model':'U43QCN1','hardware':'mt9632','board':'changhong4k','version_id':'CHANGHONGTV.2021.U43QCN1','screen_param':'3840-2160-220','cast_model':'U43QCN1'},{'source':'changhong_4k_pool.UD65YC5500UA','brand':'CHANGHONG','manufacturer':'CHANGHONG','model':'UD65YC5500UA','report_model':'UD65YC5500UA','hardware':'mt9632','board':'changhong4k','version_id':'CHANGHONGTV.2020.UD65YC5500UA','screen_param':'3840-2160-260','cast_model':'UD65YC5500UA'}]
def random_device_template ()->dict :
    pool_8k =[t for t in DEVICE_PROFILE_POOL if '8k'in t .get ('source','')]
    return secrets .choice (pool_8k if pool_8k else DEVICE_PROFILE_POOL )
def device_profile_from_template (template :dict ,android_id :str ,mac :str )->DeviceProfile :
    brand_id =sanitize_profile_id (template ['brand'])
    model_id =sanitize_profile_id (template ['model'])
    device =f'{brand_id }_{model_id }'
    product =f'{brand_id }_{model_id }'
    return DeviceProfile (android_id =android_id ,mac =mac ,hardware =template ['hardware'],board =template ['board'],brand =template ['brand'],device =device ,manufacturer =template ['manufacturer'],model =template ['model'],product =product ,tags ='release-keys',build_type ='user',user ='build',resolution =resolution_from_screen_param (template ['screen_param']),display =f"{template ['model']}-user 13 {template ['version_id']} 2024 release-keys",version_id =template ['version_id'],host =f'{brand_id }-tv-build',fingerprint =f"{template ['manufacturer']}/{product }/{device }:13/{template ['version_id']}/2024:user/release-keys",report_model =template ['report_model'])
def default_device_state ()->DeviceState :
    template =random_device_template ()
    profile =device_profile_from_template (template ,random_hex_string (16 ),random_mac_address ())
    return DeviceState (schema_version =1 ,profile_source =template ['source'],profile =profile ,screen_param =template ['screen_param'],cast_model =template ['cast_model'],x_uid =compute_x_uid (profile ),cloud_guid ='',registered_at =0.0 ,updated_at =now_f64 ())
def create_and_save_new_device (path :str )->DeviceState :
    new_state =default_device_state ()
    new_state .updated_at =now_f64 ()
    try :
        save_device_state (path ,new_state )
    except OSError :
        pass 
    return new_state 
def binary_dir ()->str :
    return os .path .dirname (os .path .abspath (__file__ ))or '.'
def load_device_state (path :str ):
    try :
        with open (path ,encoding ='utf-8')as f :
            text =f .read ()
    except OSError :
        return (default_device_state (),False )
    try :
        data =json .loads (text )
    except ValueError :
        return (default_device_state (),False )
    try :
        profile =DeviceProfile .from_dict (data .get ('profile',{}))
        state =DeviceState (schema_version =int (data .get ('schema_version',1 )),profile_source =str (data .get ('profile_source','')),profile =profile ,screen_param =str (data .get ('screen_param','')),cast_model =str (data .get ('cast_model','')),x_uid =str (data .get ('x_uid','')),cloud_guid =str (data .get ('cloud_guid','')),registered_at =float (data .get ('registered_at',0.0 )),updated_at =float (data .get ('updated_at',0.0 )))
    except (ValueError ,TypeError ,AttributeError ):
        return (default_device_state (),False )
    if len (state .profile .android_id )!=16 or not state .profile .mac :
        return (default_device_state (),False )
    state .x_uid =compute_x_uid (state .profile )
    if not state .screen_param :
        state .screen_param ='7680-4320-280'
    if not state .cast_model :
        state .cast_model =state .profile .model 
    return (state ,True )
def save_device_state (path :str ,state :DeviceState )->None :
    tmp_path =path +f'.tmp.{os .getpid ()}.{threading .get_ident ()}.{secrets .token_hex (4 )}'
    try :
        parent =os .path .dirname (os .path .abspath (path ))
        if parent :
            os .makedirs (parent ,exist_ok =True )
        with open (tmp_path ,'w',encoding ='utf-8')as f :
            f .write (json .dumps (dataclasses .asdict (state ),indent =2 ,ensure_ascii =False ,sort_keys =True )+'\n')
            f .flush ()
            os .fsync (f .fileno ())
        os .replace (tmp_path ,path )
    except OSError :
        try :
            if os .path .exists (tmp_path ):
                os .remove (tmp_path )
        except OSError :
            pass 
def infer_os_version (profile :DeviceProfile )->str :
    if ':'in profile .fingerprint :
        tail =profile .fingerprint .split (':',1 )[1 ]
        if '/'in tail :
            return tail .split ('/',1 )[0 ]
    return ''
def infer_sdk_int (profile :DeviceProfile )->str :
    major =infer_os_version (profile ).split ('.')[0 ]if infer_os_version (profile )else ''
    return {'13':'33','12':'31','11':'30','10':'29','9':'28','8':'26','7':'24','6':'23'}.get (major ,'')
def compute_x_uid (profile :DeviceProfile )->str :
    build_identity_str ='1698'+profile .hardware +profile .board +profile .brand +profile .device +profile .manufacturer +profile .model +profile .product +profile .tags +profile .build_type +profile .user +profile .resolution +profile .mac 
    uuid_part =java_uuid_from_hashes (java_string_hashcode (build_identity_str ),java_string_hashcode (profile .model ))
    return sha1_upper (f'{profile .android_id }|{uuid_part }')
def build_identity (profile :DeviceProfile ,app_channel :str ,version :str )->Identity :
    x_uid =compute_x_uid (profile )
    x_fingerprint ,ts ,_day0 =compute_fingerprint (x_uid ,current_time_ms ())
    headers ={'Accept':'application/json','Accept-Language':DEFAULT_ACCEPT_LANGUAGE ,'Referer':'api.cctv.cn','User-Agent':'cctv_app_tv','UID':profile .android_id ,'appChannel':app_channel ,'X-Uid':x_uid ,'X-Fingerprint':x_fingerprint ,'X-Version':version ,'Content-Type':'application/json; charset=utf-8','Connection':'Keep-Alive','Accept-Encoding':'gzip','Cache-Control':'no-cache'}
    return Identity (x_uid =x_uid ,x_fingerprint =x_fingerprint ,fingerprint_timestamp_ms =ts ,headers =headers )
def next_request_timestamp_ms ()->int :
    return current_time_ms ()
def fresh_headers (template :dict ,content_type :str ,accept =None ,force_ts =None )->dict :
    headers ={}
    if accept is not None :
        headers ['Accept']=accept 
    req_ts =force_ts if force_ts is not None else next_request_timestamp_ms ()
    headers ['X-Timestamp']=str (req_ts )
    headers ['X-Nonce']=str (uuid .uuid4 ())
    for key in ('Accept-Language', 'Referer', 'User-Agent', 'UID', 'appChannel', 'X-Uid', 'X-Fingerprint', 'X-Version'):
        if key in template:
            headers[key] = template[key]
    if content_type :
        headers ['Content-Type']=content_type 
    for key in ('Connection','Accept-Encoding','Cache-Control'):
        if key in template :
            headers [key ]=template [key ]
    return headers 
def compact_json_bytes (value ,escape_forward_slashes :bool )->bytes :
    text =json .dumps (value ,separators =(',',':'),ensure_ascii =False ,sort_keys =True )
    if escape_forward_slashes :
        text =text .replace ('/','\\/')
    return text .encode ('utf-8')
def normalize_aes_key (value :str )->bytes :
    raw =value .encode ('utf-8')
    return (raw +b'\x00'*32 )[:32 ]
def aes_gcm_decrypt_b64 (value :str ,key :str )->str :
    try :
        raw =base64 .b64decode (value ,validate =True )
    except (binascii .Error ,ValueError )as e :
        raise YsptpError (f'base64 decode failed: {e }')
    if len (raw )<=12 :
        raise YsptpError ('AES-GCM payload too short')
    try :
        plain =aes_gcm_decrypt (normalize_aes_key (key ),raw [:12 ],raw [12 :])
    except ValueError :
        raise YsptpError ('AES-GCM decrypt failed')
    try :
        return plain .decode ('utf-8')
    except UnicodeDecodeError as e :
        raise YsptpError (f'AES-GCM plaintext is not UTF-8: {e }')
def aes_gcm_encrypt_b64 (value :str ,key :str )->str :
    nonce =secrets .token_bytes (12 )
    try :
        encrypted =aes_gcm_encrypt (normalize_aes_key (key ),nonce ,value .encode ('utf-8'))
    except ValueError :
        raise YsptpError ('AES-GCM encrypt failed')
    return base64 .b64encode (nonce +encrypted ).decode ('ascii')
def rsa_encrypt_device_id (device_id :str )->str :
    try :
        der =base64 .b64decode (RSA_PUBLIC_KEY_B64 ,validate =True )
    except (binascii .Error ,ValueError )as e :
        raise YsptpError (f'RSA public key base64 decode failed: {e }')
    n ,e =parse_spki_rsa_pubkey (der )
    k =(n .bit_length ()+7 )//8 
    hlen =32 
    chunk_size =k -2 *hlen -2 
    out =bytearray ()
    data =device_id .encode ('utf-8')
    for i in range (0 ,len (data ),chunk_size ):
        chunk =data [i :i +chunk_size ]
        out +=rsa_oaep_sha256_encrypt (der ,chunk ,secrets .token_bytes (hlen ))
    return base64 .b64encode (bytes (out )).decode ('ascii')
def report_model_from_build (profile :DeviceProfile )->str :
    return profile .model .replace (profile .manufacturer ,'').replace (' ','')
def app_start_field (value ,limit :int )->str :
    return str (value )[:limit ]if limit >=0 else str (value )
def build_report_common_value (profile :DeviceProfile ,x_uid :str ,app_channel :str ,version :str ,sdk_version :str ,data_time_ms :int )->dict :
    model =profile .report_model or report_model_from_build (profile )
    return {'cctv_id':app_start_field (x_uid ,64 ),'device_id':app_start_field (profile .android_id ,64 ),'idfa':'','idfv':'','user_id':'','app_key':app_start_field (REPORT_APP_KEY ,64 ),'imei':'','android_id':app_start_field (profile .android_id ,64 ),'mac':app_start_field (profile .mac ,64 ),'device_builder_type':app_start_field (profile .build_type ,64 ),'device_hardware':app_start_field (profile .hardware ,64 ),'device_board':app_start_field (profile .board ,64 ),'device_brand':app_start_field (profile .brand ,64 ),'device_params':app_start_field (profile .device ,64 ),'device_display':app_start_field (profile .display ,64 ),'device_version_id':app_start_field (profile .version_id ,64 ),'device_host':app_start_field (profile .host ,128 ),'device_product':app_start_field (profile .product ,64 ),'device_tags':app_start_field (profile .tags ,64 ),'device_user':app_start_field (profile .user ,30 ),'device_fingerprint':app_start_field (profile .fingerprint ,128 ),'device_manufacturer':app_start_field (profile .manufacturer ,64 ),'device_model':app_start_field (model ,50 ),'device_resolution':app_start_field (profile .resolution ,20 ),'system_type':'Android','device_type':'TV','app_language':'CHINESE','app_version':app_start_field (version ,30 ),'sdk_version':app_start_field (sdk_version ,30 ),'os_version':app_start_field (infer_os_version (profile ),20 ),'app_channel':app_start_field (app_channel ,50 ),'data_time':app_start_field (data_time_ms ,13 )}
def build_app_start_body (profile :DeviceProfile ,x_uid :str ,app_channel :str ,version :str ,data_time_ms :int )->dict :
    return {'key':'app_start_d1','value':build_report_common_value (profile ,x_uid ,app_channel ,version ,'',data_time_ms )}
def build_collect_headers (profile :DeviceProfile )->dict :
    release =infer_os_version (profile )
    return {'Content-type':'application/x-www-form-urlencoded','Charset':'UTF-8','User-Agent':'Dalvik/2.1.0 (Linux; U; Android '+(release if release else 'Android')+f'; {profile .model } Build/{profile .version_id })','Connection':'Keep-Alive','Accept-Encoding':'gzip'}
def parse_result_code (value )->int |None :
    if isinstance (value ,dict ):
        for key in ('result','code','errCode','errcode','ret'):
            if key in value :
                raw =value [key ]
                if isinstance (raw ,bool ):
                    continue 
                if isinstance (raw ,int ):
                    return raw 
                if isinstance (raw ,str ):
                    try :
                        return int (raw )
                    except ValueError :
                        pass 
        for key in ('data','error','response'):
            if key in value :
                found =parse_result_code (value [key ])
                if found is not None :
                    return found 
    return None 
def extract_guid (value )->str :
    if isinstance (value ,dict ):
        data =value .get ('data')
        if isinstance (data ,dict ):
            guid =data .get ('guid')
            if isinstance (guid ,str ):
                return guid 
    return ''
def root_headers (version :str )->dict :
    return {'X-Uid':'ROOT','X-Fingerprint':'ROOT','X-Nonce':str (uuid .uuid4 ()),'X-Timestamp':str (next_request_timestamp_ms ()),'X-Version':version ,'UID':'ROOT','Referer':'api.cctv.cn','User-Agent':'cctv_app_tv','appChannel':'ROOT','Connection':'Keep-Alive','Accept-Encoding':'gzip'}
def build_vdn_appcommon (version :str )->str :
    return json .dumps ({'adid':'','av':version ,'an':VDN_APP_NAME ,'ap':'cctv_app_tv'},separators =(',',':'),ensure_ascii =False ,sort_keys =True )
def url_host (url :str )->str :
    try :
        return urllib .parse .urlsplit (url ).hostname or ''
    except ValueError :
        return ''
def live_playback_host_needs_signed_headers (host :str )->bool :
    lower =host .lower ()
    return 'liveali'in lower or 'liveten'in lower 
def default_cctv_playback_headers (uid :str )->dict :
    return {'UID':uid ,'APPID':AK ,'Referer':'api.cctv.cn','User-Agent':'cctv_app_tv'}
def cctv_playback_headers_for_entry (entry :ChannelEntry )->dict :
    headers =default_cctv_playback_headers (entry .android_id )
    for key in ('UID','APPID','APPRANDOMSTR','Referer','User-Agent','APPSIGN'):
        value =entry .playback_headers .get (key )
        if value :
            headers [key ]=value 
    return headers 
def entry_missing_signed_playback_headers (entry :ChannelEntry )->bool :
    host =entry .final_host or url_host (entry .final_url )
    if not live_playback_host_needs_signed_headers (host ):
        return False 
    for key in ('APPID','APPSIGN','APPRANDOMSTR'):
        value =entry .playback_headers .get (key ,'')
        if not value .strip ():
            return True 
    return False 
def ts_path_matches_final_url (ts_path :str ,final_url :str )->bool :
    try :
        parsed =urllib .parse .urlsplit (final_url )
    except ValueError :
        return False 
    prefix =parsed .path 
    if prefix .endswith ('.m3u8'):
        prefix =prefix [:-len ('.m3u8')]
    return bool (prefix )and ts_path .startswith (prefix )
def generate_app_random_str ()->str :
    return f'{secrets .randbits (32 ):08x}-0000-{secrets .randbits (32 )&65535 :04x}-0000-00000000{secrets .randbits (32 )&65535 :04x}'
def compute_vdn_code (app_secret :str ,random_str =None ):
    r =random_str if random_str is not None else generate_app_random_str ()
    return (md5_hex (f'{AK }{app_secret }{r }'),r )
def is_ts_url (value :str )->bool :
    try :
        path =urllib .parse .urlsplit (value ).path 
    except ValueError :
        return False 
    return path .lower ().endswith ('.ts')
def _rs_lines (text :str ):
    norm =text .replace ('\r\n','\n')
    lines =norm .split ('\n')
    if norm .endswith ('\n'):
        lines .pop ()
    return [ln [:-1 ]if ln .endswith ('\r')else ln for ln in lines ]
def rewrite_playlist_urls (text :str ,base_url :str )->str :
    try :
        parts =urllib .parse .urlsplit (base_url )
        has_base =bool (parts .scheme and parts .netloc )
    except ValueError :
        has_base =False 
    out =[]
    for line in _rs_lines (text ):
        stripped =line .strip ()
        if has_base and stripped.startswith('#EXT-X-') and 'URI="' in stripped:
            line = re.sub(r'([:,]URI=")([^"]+)(")', lambda m: m[1] + urllib.parse.urljoin(base_url, m[2]) + m[3], line)
        if not stripped or stripped .startswith ('#'):
            out .append (line )
        elif has_base :
            out .append (urllib .parse .urljoin (base_url ,stripped ))
        else :
            out .append (stripped )
    return ''.join ((ln +'\n'for ln in out ))
def header_value_clean (value :str )->str :
    return value .replace ('\r','').replace ('\n','')
def form_urlencode_value (s :str )->str :
    out =[]
    for byte in s .encode ('utf-8'):
        ch =chr (byte )
        if ch .isascii ()and (ch .isalnum ()or ch in '*-._'):
            out .append (ch )
        elif byte ==32 :
            out .append ('+')
        else :
            out .append (f'%{byte :02X}')
    return ''.join (out )
def form_encode (pairs )->bytes :
    return '&'.join ((f'{form_urlencode_value (k )}={form_urlencode_value (v )}'for k ,v in pairs )).encode ('utf-8')
def _normalize_network_error (e :Exception )->str :
    if isinstance (e ,ConnectionRefusedError ):
        return f'connection refused: {e }'
    if isinstance (e ,ConnectionResetError ):
        return f'connection reset by peer: {e }'
    if isinstance (e ,(socket .timeout ,TimeoutError )):
        return f'operation timed out: {e }'
    if isinstance (e ,socket .gaierror ):
        return f'failed to lookup address: {e }'
    if isinstance (e ,urllib .error .URLError ):
        reason =e .reason 
        if isinstance (reason ,Exception ):
            return _normalize_network_error (reason )
        return f'network error: {e }'
    return f'network error: {e }'
class HttpResponse :
    def __init__ (self ,status :int ,reason :str ,headers :dict ,body :bytes ):
        self .status =status 
        self .reason =reason 
        self .headers =headers 
        self .body =body 
    def text (self )->str :
        return self .body .decode ('utf-8',errors ='replace')
class HttpClient :
    def __init__ (self ,timeout :float ,insecure_tls :bool ):
        self ._timeout =max (timeout ,0.1 )
        if insecure_tls :
            self ._ctx =ssl ._create_unverified_context ()
        else :
            self ._ctx =ssl .create_default_context ()
        jar =http .cookiejar .CookieJar ()
        https_handler =urllib .request .HTTPSHandler (context =self ._ctx )
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), https_handler)
        self ._jar =jar 
    def _send (self ,method :str ,url :str ,headers :dict ,data :bytes |None )->HttpResponse :
        req =urllib .request .Request (url ,data =data ,method =method )
        for k ,v in headers .items ():
            req .add_header (k ,v )
        try :
            try :
                with self ._opener .open (req ,timeout =self ._timeout )as resp :
                    status =resp .status 
                    reason =resp .reason or ''
                    hdrs ={k .lower ():v for k ,v in resp .headers .items ()}
                    body =resp .read ()
            except urllib .error .HTTPError as e :
                status =e .code 
                reason =e .reason or ''
                try :
                    hdrs ={k .lower ():v for k ,v in e .headers .items ()}if e .headers else {}
                except Exception :
                    hdrs ={}
                try :
                    body =e .read ()
                except Exception :
                    body =b''
        except Exception as e :
            raise YsptpError (_normalize_network_error (e ))
        if 'gzip'in hdrs .get ('content-encoding','').lower ():
            try :
                body =gzip .decompress (body )
            except (OSError ,EOFError ):
                pass 
        return HttpResponse (status ,reason ,hdrs ,body )
    def get (self ,url :str ,headers :dict )->HttpResponse :
        return self ._send ('GET',url ,headers ,None )
    def post_bytes (self ,url :str ,headers :dict ,data :bytes )->HttpResponse :
        return self ._send ('POST',url ,headers ,data )
    def post_json (self ,url :str ,headers :dict ,body )->HttpResponse :
        data =json .dumps (body ,separators =(',',':'),ensure_ascii =False ,sort_keys =True ).encode ('utf-8')
        return self ._send ('POST',url ,headers ,data )
    def post_form (self ,url :str ,headers :dict ,pairs )->HttpResponse :
        return self ._send ('POST',url ,headers ,form_encode (pairs ))
def response_json (resp :HttpResponse ):
    status =resp .status 
    text =resp .text ()
    try :
        value =json .loads (text )
    except ValueError :
        value =None 
    return (status ,text ,value )
def http_status_text (status :int ,reason :str )->str :
    return f'{status } {reason }'.strip ()if reason else str (status )
class ResolverState :
    def __init__ (self ):
        self .cache :dict [str ,ChannelEntry ]={}
        self .playlist_cache :dict [str ,PlaylistCacheEntry ]={}
        self .background_refreshing :dict [str ,float ]={}
        self .channel_failures :dict [str ,tuple [float ,str ,int ]]={}
        self .generation =0 
        self .session_generation =0 
        self .sessions :dict [int ,AppSession ]={}
        self .channel_slot_map :dict [str ,int ]={}
        self .slot_last_reset :dict [int ,float ]={}
        self .last_control_request_at =0.0 
        self .last_business_end_at =0.0 
        self .refreshing_channel =''
        self .last_error =''
        self .last_error_at =0.0 
        self .identity_reset_error_count =0 
        self .channel_last_access :dict [str ,float ]={}
        self .identity_reset_count =0 
        self .last_identity_reset_at =0.0 
        self .last_identity_reset_reason =''
        self .ad_display =False 
        self .zap_channel =''
        self .zap_time =0.0 
        self .zap_pending =''
        self .zap_generation =0 
        self .zap_times :dict [str ,float ]={}
        self .zap_pending_channels :set [str ]=set ()
        self .zap_generations :dict [str ,int ]={}
        self .allowed_ts_hosts :set [str ]=set ()
        self .verified_final_urls :set [str ]=set ()
        self .last_device_wipe_at =0.0 
        self .device_wipe_day =''
        self .device_wipe_count =0 
    @property 
    def app_session (self ):
        return self .sessions .get (0 )or (list (self .sessions .values ())[0 ]if self .sessions else None )
    @app_session .setter 
    def app_session (self ,val ):
        if val is not None :
            self .sessions [0 ]=val 
        else :
            self .sessions .pop (0 ,None )
@dataclasses .dataclass 
class AppSession :
    profile :DeviceProfile 
    identity :Identity 
    client :HttpClient 
    session_key :str 
    cloud_guid :str 
    version :str 
    screen_param :str 
    cast_model :str 
    created_at :float 
    generation :int 
    last_heartbeat_at :float 
    heartbeat_count :int 
    last_heartbeat_result :str 
    last_heartbeat_error :str 
    linked_channels :set =dataclasses .field (default_factory =set )
class RefreshQueue :
    def __init__ (self ):
        self .cond =threading .Condition ()
        self .queued :collections .deque [str ]=collections .deque ()
        self .queued_channels :dict [str ,float ]={}
        self .running_channel =''
        self .running_started_at =0.0 
        self .enqueued_total =0 
        self .dropped_total =0 
        self .completed_total =0 
        self .failed_total =0 
        self .last_enqueued_at =0.0 
        self .last_finished_at =0.0 
        self .last_dropped_at =0.0 
        self .last_drop_reason =''
class HttpQueue :
    def __init__ (self ):
        self .cond =threading .Condition ()
        self .queued :collections .deque =collections .deque ()
        self .active_workers =0 
        self .enqueued_total =0 
        self .rejected_total =0 
        self .completed_total =0 
        self .panicked_total =0 
        self .last_enqueued_at =0.0 
        self .last_completed_at =0.0 
        self .last_rejected_at =0.0 
class Resolver :
    def __init__ (self ,args :argparse .Namespace ):
        self .args =args 
        self .generic_client =HttpClient (args .timeout ,args .insecure_tls )
        self .state =ResolverState ()
        self .state_lock =threading .Lock ()
        self .control_lock =threading .RLock ()
        self .playlist_locks_lock =threading .Lock ()
        self .playlist_locks :dict [str ,threading .Lock ]={}
        self .refresh_queue =RefreshQueue ()
        self .http_queue =HttpQueue ()
        self .state .cache =load_cache (args .meta_json )
    def start_heartbeat (self ):
        def loop ():
            while True :
                time .sleep (max (self .args .heartbeat_interval ,1.0 ))
                try :
                    self .send_heartbeat ()
                except Exception :
                    pass 
        t =threading .Thread (target =loop ,daemon =True ,name ='heartbeat-keeper')
        t .start ()
    def start_refresh_worker (self ):
        t =threading .Thread (target =self .refresh_worker_loop ,daemon =True ,name ='refresh-worker')
        t .start ()
    def enqueue_background_refresh (self ,channel :str ):
        now =now_f64 ()
        q =self .refresh_queue 
        with q .cond :
            if q .running_channel ==channel or channel in q .queued_channels :
                return ('already_active','')
            limit =int (self .args .background_refresh_queue_limit )
            if limit ==0 or len (q .queued )>=limit :
                q .dropped_total +=1 
                q .last_dropped_at =now 
                if limit ==0 :
                    q .last_drop_reason =f'background refresh queue disabled; channel={channel }'
                else :
                    q .last_drop_reason =f'background refresh queue full ({len (q .queued )}/{limit }); channel={channel }'
                return ('rejected',q .last_drop_reason )
            q .queued .append (channel )
            q .queued_channels [channel ]=now 
            q .enqueued_total +=1 
            q .last_enqueued_at =now 
            q .cond .notify ()
            return ('enqueued','')
    def refresh_worker_loop (self ):
        q =self .refresh_queue 
        while True :
            with q .cond :
                while not q .queued :
                    q .cond .wait ()
                channel =q .queued .popleft ()
                q .queued_channels .pop (channel ,None )
                q .running_channel =channel 
                q .running_started_at =now_f64 ()
            ok =self .refresh_channel_background (channel )
            with q .cond :
                q .running_channel =''
                q .running_started_at =0.0 
                q .last_finished_at =now_f64 ()
                if ok :
                    q .completed_total +=1 
                else :
                    q .failed_total +=1 
    @contextlib .contextmanager 
    def control_request_slot (self ,_label :str ):
        min_interval =max (0.0 ,float (self .args .refresh_interval ))
        while True :
            with self .state_lock :
                last =self .state .last_control_request_at 
                wait =0.0 if last <=0.0 else min_interval -(now_f64 ()-last )
            if wait <=0.0 :
                break 
            time .sleep (wait )
        jitter =self .control_step_jitter_duration ()
        if jitter is not None :
            time .sleep (jitter )
        try :
            yield 
        finally :
            with self .state_lock :
                self .state .last_control_request_at =now_f64 ()
    def control_step_jitter_duration (self ):
        min_ms =int (self .args .control_step_jitter_min_ms )
        max_ms =int (self .args .control_step_jitter_max_ms )
        if max_ms ==0 :
            return None 
        upper =max (max_ms ,min_ms )
        span =upper -min_ms 
        extra =secrets .randbelow (span +1 )if span else 0 
        return (min_ms +extra )/1000.0 
    def app_session_fresh (self ,sess :AppSession )->bool :
        return float (self .args .session_ttl )<=0.0 or now_f64 ()-sess .created_at <float (self .args .session_ttl )
    def app_session_ttl_remaining (self ,sess :AppSession ):
        if float (self .args .session_ttl )<=0.0 :
            return None 
        return float (self .args .session_ttl )-(now_f64 ()-sess .created_at )
    def slot_device_json_path (self ,slot :int )->str :
        base =self .args .device_json 
        if slot ==0 :
            return base 
        root ,ext =os .path .splitext (base )
        return f'{root }-slot{slot }{ext }'
    def evict_idle_links (self ,app_session ,idle_sec =15.0 ):
        now =now_f64 ()
        with self .state_lock :
            last =dict (self .state .channel_last_access )
        for ch_slug in list (app_session .linked_channels ):
            if now -last .get (ch_slug ,0.0 )>idle_sec :
                app_session .linked_channels .discard (ch_slug )
    def zap_debounced (self ,channel :str )->bool :
        if channel in TRUE_4K_CHANNELS :
            return False 
        try :
            debounce =float (getattr (self .args ,'zap_debounce',10.0 ))
        except (TypeError ,ValueError ):
            debounce =10.0 
        if debounce <=0.0 :
            return False 
        now =now_f64 ()
        with self .state_lock :
            entry =self .state .cache .get (channel )
            if entry is not None and entry .fresh (now )and not entry_missing_signed_playback_headers (entry ):
                return False 
            sess =self .state .sessions .get (0 )
            if sess is not None and channel in sess .linked_channels and entry is not None and (now -entry .expires_at <30.0 ):
                return False 
            self .state .zap_channel =channel 
            if channel in self .state .zap_pending_channels :
                return True 
            ch_zap_time =self .state .zap_times .get (channel ,0.0 )
            if ch_zap_time <=0.0 or (now -ch_zap_time >max (debounce *3.0 ,30.0 )):
                ch_zap_time =now 
                self .state .zap_times [channel ]=now 
                self .state .zap_time =now 
            if now -ch_zap_time <debounce :
                self .state .zap_pending =channel 
                self .state .zap_pending_channels .add (channel )
                self .state .zap_generation +=1 
                gen =self .state .zap_generations .get (channel ,0 )+1 
                self .state .zap_generations [channel ]=gen 
                delay =max (0.1 ,debounce -(now -ch_zap_time ))
                threading .Thread (target =self ._zap_resolve_worker ,args =(channel ,gen ,delay ),daemon =True ).start ()
                return True 
            return False 
    def _zap_resolve_worker (self ,channel :str ,gen :int ,delay :float ):
        global _device_transport_fails ,_device_transport_cooldown_until 
        time .sleep (delay )
        if _active_catchup_count >0 or (_latest_live_slug and _latest_live_slug !=channel )or time .monotonic ()<_device_transport_cooldown_until or self .is_channel_in_cooldown (channel ):
            with self .state_lock :
                self .state .zap_pending_channels .discard (channel )
                if self .state .zap_pending ==channel :
                    self .state .zap_pending =''
            return 
        now =now_f64 ()
        with self .state_lock :
            if gen !=self .state .zap_generations .get (channel ,0 ):
                self .state .zap_pending_channels .discard (channel )
                return 
            last_acc =self .state .channel_last_access .get (channel ,0.0 )
            if (now -last_acc >max (delay +2.0 ,12.0 ))or (self .state .zap_channel !=channel and now -last_acc >3.5 ):
                self .state .zap_pending_channels .discard (channel )
                self .state .zap_times .pop (channel ,None )
                if self .state .zap_pending ==channel :
                    self .state .zap_pending =''
                return 
        if not self .control_lock .acquire (blocking =False ):
            with self .state_lock :
                self .state .zap_pending_channels .discard (channel )
                if self .state .zap_pending ==channel :
                    self .state .zap_pending =''
            return 
        prev_fail =self .get_channel_failure_info (channel )
        try :
            if _active_catchup_count >0 or (_latest_live_slug and _latest_live_slug !=channel )or time .monotonic ()<_device_transport_cooldown_until or self .is_channel_in_cooldown (channel ):
                return 
            entry =self .ensure_channel (channel ,force =False )
            if server_port >0 :
                self .fetch_playlist (entry ,f'http://127.0.0.1:{server_port }')
            _device_transport_fails =0 
            _device_transport_cooldown_until =0.0 
            log (f'[{channel }] 高码率后台预取完成, 继续停留将自动升级',min_interval =10.0 )
        except Exception as e :
            err_low =str (e ).lower ()
            if any ((tok in err_low for tok in ('connection refused','timed out','network is unreachable','name or service not known','upstream segment','upstream m3u8'))):
                _device_transport_fails +=1 
                if _device_transport_fails >=2 :
                    _device_transport_cooldown_until =time .monotonic ()+120.0 
            else :
                _device_transport_fails =0 
            with self .state_lock :
                self .state .cache .pop (channel ,None )
                self .state .playlist_cache .pop (channel ,None )
                cur_fail =self .state .channel_failures .get (channel )
                if cur_fail is None or cur_fail ==prev_fail :
                    fail_cnt =(cur_fail [2 ]+1 )if cur_fail else 1 
                    self .state .channel_failures [channel ]=(now_f64 (),str (e ),fail_cnt )
            log (f'[{channel }] 高码率后台预取失败: {e }, 继续 1080p',min_interval =10.0 )
        finally :
            self .control_lock .release ()
            with self .state_lock :
                self .state .zap_pending_channels .discard (channel )
                if self .state .zap_pending ==channel :
                    self .state .zap_pending =''
    def rotate_device_on_400 (self ,reason :str )->bool :
        now =now_f64 ()
        with self .state_lock :
            if now -self .state .last_device_wipe_at <300.0 :
                return False 
            day =time .strftime ('%Y-%m-%d',time .localtime (now ))
            if self .state .device_wipe_day !=day :
                self .state .device_wipe_day =day 
                self .state .device_wipe_count =0 
            if self .state .device_wipe_count >=5 :
                log ('[设备] 24小时内已自动换新身份 5 次，停止自动更换，请手动检查网络或设备',min_interval =60.0 )
                return False 
            self .state .last_device_wipe_at =now 
            self .state .device_wipe_day =day 
            self .state .device_wipe_count +=1 
            wipe_no =self .state .device_wipe_count 
            target =self .slot_device_json_path (0 )
            self .state .sessions .pop (0 ,None )
            self .state .cache .clear ()
            self .state .playlist_cache .clear ()
            self .state .channel_failures .clear ()
            self .state .channel_last_access .clear ()
        create_and_save_new_device (target )
        log (f'[设备] 检测到 400 ({reason })，旧身份已废弃，换新设备身份 (5分钟内仅一次，今日第 {wipe_no } 次)')
        return True 
    def get_slot_for_channel (self ,channel :str )->int :
        return 0 
    def ensure_slot_session (self ,slot :int )->AppSession :
        with self .state_lock :
            sess =self .state .sessions .get (slot )
            if sess is not None and self .app_session_fresh (sess ):
                rem =self .app_session_ttl_remaining (sess )
                if rem is None or rem >300.0 :
                    return sess 
        with self .control_lock :
            with self .state_lock :
                sess =self .state .sessions .get (slot )
                if sess is not None and self .app_session_fresh (sess ):
                    rem =self .app_session_ttl_remaining (sess )
                    if rem is None or rem >300.0 :
                        return sess 
                self .state .session_generation +=1 
                gen =self .state .session_generation 
            target_json =self .slot_device_json_path (slot )
            sess =self .bootstrap_session (gen ,save_to_disk =True ,fast =True ,device_json =target_json )
            with self .state_lock :
                cur =self .state .sessions .get (slot )
                if cur is None or not self .app_session_fresh (cur )or cur .generation <gen :
                    self .state .sessions [slot ]=sess 
                else :
                    sess =cur 
            return sess 
    def record_recoverable_error (self ,reason :str )->bool :
        if not is_identity_recoverable_error (reason ):
            return False 
        threshold =int (self .args .identity_reset_error_threshold )
        if threshold ==0 :
            return False 
        with self .state_lock :
            if self .state .last_identity_reset_at >0.0 and now_f64 ()-self .state .last_identity_reset_at <float (self .args .identity_reset_cooldown ):
                return False 
            self .state .identity_reset_error_count =min (self .state .identity_reset_error_count +1 ,2 **31 -1 )
            should_reset =self .state .identity_reset_error_count >=threshold 
        try :
            self .write_meta ()
        except Exception :
            pass 
        return False 
    def clear_recoverable_error_count (self ):
        with self .state_lock :
            self .state .identity_reset_error_count =0 
    def is_channel_in_cooldown (self ,channel :str )->bool :
        with self .state_lock :
            fail =self .state .channel_failures .get (channel )
            if fail is None :
                return False 
            failed_at ,_ ,fail_count =fail 
            if fail_count <=1 :
                cooldown =15.0 
            elif fail_count ==2 :
                cooldown =60.0 
            else :
                cooldown =120.0 
            return (now_f64 ()-failed_at )<cooldown 
    def get_channel_failure_info (self ,channel :str ):
        with self .state_lock :
            return self .state .channel_failures .get (channel )
    def clear_channel_cooldown (self ,channel :str ):
        with self .state_lock :
            self .state .channel_failures .pop (channel ,None )
    def ensure_channel (self ,channel :str ,force :bool =False )->ChannelEntry :
        now =now_f64 ()
        if not force :
            with self .state_lock :
                entry =self .state .cache .get (channel )
                if entry is not None :
                    if entry .fresh (now )and (not entry_missing_signed_playback_headers (entry )):
                        return entry 
                    if entry .stale_usable (now ,float (self .args .stale_while_refresh_ttl ))and (not entry_missing_signed_playback_headers (entry )):
                        retry_at =entry .last_refresh_failed_at +float (self .args .refresh_error_cooldown )
                        started =self .state .background_refreshing .get (channel )
                        should_refresh =now >=retry_at and (started is None or now -started >300.0 )
                        clone =entry 
                        if should_refresh :
                            self .state .background_refreshing [channel ]=now 
                            status ,reason =self .enqueue_background_refresh (channel )
                            if status =='rejected':
                                self .state .background_refreshing .pop (channel ,None )
                                e2 =self .state .cache .get (channel )
                                if e2 is not None :
                                    e2 .last_refresh_error =reason 
                                    e2 .last_refresh_failed_at =now 
                        return clone 
                fail =self .state .channel_failures .get (channel )
                if fail is not None :
                    failed_at ,err_msg ,fail_count =fail 
                    if fail_count <=1 :
                        cooldown =15.0 
                    elif fail_count ==2 :
                        cooldown =60.0 
                    else :
                        cooldown =120.0 
                    elapsed =now -failed_at 
                    if elapsed <cooldown :
                        raise YsptpError (f'channel {channel } in cooldown ({int (elapsed )}s/{int (cooldown )}s): {err_msg }')
        with self .control_lock :
            now =now_f64 ()
            if not force :
                with self .state_lock :
                    entry =self .state .cache .get (channel )
                    if entry is not None and entry .fresh (now )and (not entry_missing_signed_playback_headers (entry )):
                        return entry 
            try :
                entry =self .refresh_channel_controlled (channel )
            except YsptpError as err :
                err_text =str (err )
                if 'HTTP 400'in err_text and self .rotate_device_on_400 (channel +':'+err_text [:60 ]):
                    try :
                        entry =self .refresh_channel_controlled (channel )
                    except Exception :
                        pass 
                    else :
                        self .clear_recoverable_error_count ()
                        try :
                            self .write_meta ()
                        except Exception :
                            pass 
                        return entry 
                with self .state_lock :
                    self .state .last_error =err_text 
                    self .state .last_error_at =now_f64 ()
                    last_error =self .state .last_error 
                    last_error_at =self .state .last_error_at 
                    prev =self .state .channel_failures .get (channel )
                    fail_cnt =(prev [2 ]+1 )if prev else 1 
                    self .state .channel_failures [channel ]=(last_error_at ,last_error ,fail_cnt )
                    if is_session_invalidating_error (err_text ):
                        self .state .app_session =None 
                    entry =self .state .cache .get (channel )
                    if entry is not None and entry .final_url and entry .stale_usable (last_error_at ,float (self .args .stale_while_refresh_ttl )):
                        entry .last_refresh_error =last_error 
                        entry .last_refresh_failed_at =last_error_at 
                        clone =entry 
                    else :
                        clone =None 
                did_reset =self .record_recoverable_error (err_text )
                if not did_reset :
                    try :
                        self .write_meta ()
                    except Exception :
                        pass 
                if did_reset or clone is None :
                    raise 
                return clone 
            self .clear_recoverable_error_count ()
            try :
                self .write_meta ()
            except Exception :
                pass 
            return entry 
    def refresh_channel_background (self ,channel :str )->bool :
        try :
            with self .control_lock :
                now =now_f64 ()
                with self .state_lock :
                    entry =self .state .cache .get (channel )
                    if (
                    entry is not None 
                    and entry .fresh (now )
                    and (entry .expires_at -now >180.0 )
                    and (not entry_missing_signed_playback_headers (entry ))
                    ):
                        return True 
                self .refresh_channel_controlled (channel )
                try :
                    self .write_meta ()
                except Exception :
                    pass 
            ok =True 
        except YsptpError as err :
            err_text =str (err )
            with self .state_lock :
                self .state .last_error =err_text 
                self .state .last_error_at =now_f64 ()
                last_error =self .state .last_error 
                last_error_at =self .state .last_error_at 
                prev =self .state .channel_failures .get (channel )
                fail_cnt =(prev [2 ]+1 )if prev else 1 
                self .state .channel_failures [channel ]=(last_error_at ,last_error ,fail_cnt )
                entry =self .state .cache .get (channel )
                if entry is not None :
                    entry .last_refresh_error =last_error 
                    entry .last_refresh_failed_at =last_error_at 
                if is_session_invalidating_error (err_text ):
                    self .state .app_session =None 
            did_reset =self .record_recoverable_error (err_text )
            if not did_reset :
                try :
                    self .write_meta ()
                except Exception :
                    pass 
            ok =False 
        with self .state_lock :
            self .state .background_refreshing .pop (channel ,None )
        return ok 
    def refresh_channel_controlled (self ,channel :str )->ChannelEntry :
        with self .state_lock :
            wait =float (self .args .refresh_interval )-(now_f64 ()-self .state .last_business_end_at )
        if wait >0.0 :
            time .sleep (wait )
        with self .state_lock :
            self .state .refreshing_channel =channel 
            self .state .generation +=1 
            generation =self .state .generation 
        log (f'[{channel }] 正在向央视频协议引擎请求直播源…',min_interval =10.0 )
        try :
            slot =self .get_slot_for_channel (channel )
            limit =int (getattr (self .args ,'links_per_device',6 ))
            app_session =self .ensure_slot_session (slot )
            if limit >0 and channel not in app_session .linked_channels and len (app_session .linked_channels )>=limit :
                self .evict_idle_links (app_session ,LINK_IDLE_TIMEOUT )
                if len (app_session .linked_channels )>=limit :
                    with self .state_lock :
                        oldest_ch =min (app_session .linked_channels ,key =lambda c :self .state .channel_last_access .get (c ,0.0 ))
                    app_session .linked_channels .discard (oldest_ch )
            live_id =channel_by_name (channel )
            if live_id is None :
                raise YsptpError (f'unknown channel {channel }')
            entry =self .resolve_channel_once (app_session ,channel ,live_id ,generation )
            app_session .linked_channels .add (channel )
        except YsptpError as err :
            with self .state_lock :
                self .state .last_business_end_at =now_f64 ()
                self .state .refreshing_channel =''
            raise 
        with self .state_lock :
            self .state .last_business_end_at =now_f64 ()
            self .state .refreshing_channel =''
            self .state .cache [channel ]=entry 
            self .state .playlist_cache .pop (channel ,None )
            self .state .channel_failures .pop (channel ,None )
            self .state .identity_reset_error_count =0 
            self .state .last_error =''
            if channel in ('cctv4k','cctv164k','cctv8k'):
                rate_label ='4K超高清 (36M超高码率)'if entry .rate =='36p'else ('4K (10M码率)'if entry .rate =='10p'else '4K超高清')
            elif entry .rate =='10p':
                rate_label ='高码率 (10M码率)'
            elif entry .rate =='36p':
                rate_label ='超高码率 (36M码率)'
            else :
                rate_label =entry .rate_name or entry .rate or '高码率'
            if channel in ('cctv4k','cctv164k','cctv8k')and '8K'in rate_label :
                rate_label ='4K超高清 (36M超高码率)'
            log (f'[{channel }] 直播源获取成功 (清晰度: {rate_label })',min_interval =10.0 )
        return entry 
    def new_ytpaddr_client (self )->HttpClient :
        return HttpClient (float (self .args .timeout ),bool (self .args .insecure_tls ))
    def bootstrap_session (self ,generation :int ,device_state :DeviceState |None =None ,save_to_disk :bool =True ,fast :bool =False ,device_json :str ='' )->AppSession :
        target_json =device_json or self .args .device_json 
        if device_state is None :
            device_state ,existed =load_device_state (target_json )
            if (not existed or device_state .registered_at <=0.0 )and save_to_disk :
                device_state =default_device_state ()
                device_state .updated_at =now_f64 ()
                try :
                    save_device_state (target_json ,device_state )
                except OSError :
                    pass 
        profile =device_state .profile 
        app_channel ='dangbei'
        version ='1.4.1'
        identity =build_identity (profile ,app_channel ,version )
        device_state .x_uid =identity .x_uid 
        client =self .new_ytpaddr_client ()
        app_start =self .app_start_flow (client ,profile ,identity ,app_channel ,version )
        session_key =app_start .session_key 
        try :
            cloud_guid =self .cloud_registration_flow (identity ,identity .x_uid )
        except YsptpError as reg_err :
            raise YsptpError (f'cloud device registration failed: {reg_err }')
        if not cloud_guid and device_state .cloud_guid :
            cloud_guid =device_state .cloud_guid 
        if not cloud_guid :
            raise YsptpError ('cloud device registration failed: empty guid, fallback to 1080p')
        now =now_f64 ()
        device_state .x_uid =identity .x_uid 
        device_state .updated_at =now 
        if cloud_guid :
            device_state .cloud_guid =cloud_guid 
            if device_state .registered_at <=0.0 :
                device_state .registered_at =now 
        if save_to_disk :
            try :
                save_device_state (target_json ,device_state )
            except OSError :
                pass 
        hb =self .heartbeat_flow (profile ,identity ,app_channel ,version ,cloud_guid )
        def _bg_telemetry ():
            try :
                self .collect_report (profile ,{'key':'app_start_d1','value':build_report_common_value (profile ,identity .x_uid ,app_channel ,version ,COLLECT_SDK_VERSION ,current_time_ms ())})
            except Exception :
                pass 
            try :
                self .dictionary_obtain (version )
            except Exception :
                pass 
            if cloud_guid :
                try :
                    self .device_info_report_flow (profile ,identity ,app_channel ,version ,cloud_guid )
                except Exception :
                    pass 
            try :
                self .index_flow (client ,identity ,app_channel )
            except Exception :
                pass 
            try :
                self .warmup_flow (client ,identity ,version )
            except Exception :
                pass 
        threading .Thread (target =_bg_telemetry ,daemon =True ,name ='telemetry-worker').start ()
        return AppSession (profile =profile ,identity =identity ,client =client ,session_key =session_key ,cloud_guid =cloud_guid ,version =version ,screen_param =device_state .screen_param ,cast_model =device_state .cast_model ,created_at =now_f64 (),generation =generation ,last_heartbeat_at =now_f64 (),heartbeat_count =1 ,last_heartbeat_result =hb ,last_heartbeat_error ='')
    def collect_report (self ,profile :DeviceProfile ,body :dict )->None :
        headers =build_collect_headers (profile )
        resp =self .generic_client .post_form (COLLECT_REPORT_URL ,headers ,[('info',json .dumps (body ,separators =(',',':'),ensure_ascii =False ,sort_keys =True ))])
        if not 200 <=resp .status <300 :
            raise YsptpError (f'collect report HTTP {http_status_text (resp .status ,resp .reason )}')
    def dictionary_obtain (self ,version :str )->None :
        with self .control_request_slot ('dictionary_obtain'):
            resp =self .generic_client .post_bytes (DICTIONARY_URL ,root_headers (version ),b'')
        if not 200 <=resp .status <300 :
            raise YsptpError (f'dictionary HTTP {http_status_text (resp .status ,resp .reason )}')
    def app_start_flow (self ,client :HttpClient ,profile :DeviceProfile ,identity :Identity ,app_channel :str ,version :str )->AppStartResult :
        last =''
        for attempt in range (1 ,3 ):
            if attempt >1 :
                time .sleep (float (attempt -1 ))
            with self .control_request_slot ('app_start'):
                token_time =current_time_ms ()
                xfp ,ts ,_day0 =compute_fingerprint (identity .x_uid ,token_time )
                identity .x_fingerprint =xfp 
                identity .fingerprint_timestamp_ms =ts 
                identity .headers ['X-Fingerprint']=xfp 
                body =build_app_start_body (profile ,identity .x_uid ,app_channel ,version ,current_time_ms ())
                payload =compact_json_bytes (body ,True )
                headers =fresh_headers (identity .headers ,'application/json','application/json',ts )
                headers ['UID']=''
                resp =client .post_bytes (APP_START_URL ,headers ,payload )
                status ,text ,value =response_json (resp )
                if 200 <=status <300 :
                    data =value .get ('data')if isinstance (value ,dict )else None 
                    encrypted =''
                    if isinstance (data ,dict ):
                        key_val =data .get ('key',data )
                        encrypted =key_val if isinstance (key_val ,str )else ''
                    elif isinstance (data ,str ):
                        encrypted =data 
                    if encrypted :
                        session_key =aes_gcm_decrypt_b64 (encrypted ,xfp [:32 ])
                        return AppStartResult (session_key =session_key )
                last =f'app/start HTTP {status }: {text [:300 ]}'
        raise YsptpError (last )
    def cloud_registration_flow (self ,identity :Identity ,cloud_device_id :str )->str :
        body ={'device_name':DEFAULT_DEVICE_NAME ,'device_id':rsa_encrypt_device_id (cloud_device_id )}
        with self .control_request_slot ('cloud_get'):
            resp =self .generic_client .post_json (CLOUD_GET_URL ,fresh_headers (identity .headers ,'application/json','application/json',None ),body )
        _ ,_ ,value =response_json (resp )
        result =parse_result_code (value )
        if result ==RESULT_OK :
            return extract_guid (value )
        if result !=RESULT_NEEDS_REGISTER and result !=RESULT_GET_MISSING_OR_INVALID :
            return ''
        last_result =None 
        guid =''
        for _ in range (2 ):
            with self .control_request_slot ('cloud_register'):
                resp =self .generic_client .post_json (CLOUD_REGISTER_URL ,fresh_headers (identity .headers ,'application/json','application/json',None ),body )
            _ ,_ ,value =response_json (resp )
            last_result =parse_result_code (value )
            guid =extract_guid (value )
            if guid or last_result !=RESULT_REGISTER_RETRY_LATER :
                break 
        if guid :
            return guid 
        if last_result in (RESULT_OK ,RESULT_REGISTERED_ELSEWHERE ,RESULT_GET_MISSING_OR_INVALID ):
            with self .control_request_slot ('cloud_get_after_register'):
                resp =self .generic_client .post_json (CLOUD_GET_URL ,fresh_headers (identity .headers ,'application/json','application/json',None ),body )
            _ ,_ ,value =response_json (resp )
            return extract_guid (value )
        return ''
    def device_info_report_flow (self ,profile :DeviceProfile ,identity :Identity ,app_channel :str ,version :str ,cloud_guid :str )->None :
        with self .control_request_slot ('device_info_report'):
            value =build_report_common_value (profile ,identity .x_uid ,app_channel ,version ,'',current_time_ms ())
            sdk_int =infer_sdk_int (profile )
            system_info =infer_os_version (profile )
            if sdk_int :
                system_info =sdk_int if not system_info else f'{system_info }/{sdk_int }'
            value ['version']=version 
            value ['network_status']='WiFi'
            value ['device_info']=f'{profile .brand }-{profile .model }'
            value ['manufacturer']=profile .manufacturer 
            value ['cpu_info']=''
            value ['chip_info']=profile .hardware 
            value ['ram_info']=''
            value ['memory_info']=''
            value ['system_info']=system_info 
            value ['guid']=cloud_guid 
            body ={'key':'app_device_info','value':value }
            resp =self .generic_client .post_json (REPORT_SINGLE_URL ,fresh_headers (identity .headers ,'application/json','application/json',None ),body )
            if not 200 <=resp .status <300 :
                raise YsptpError (f'device info HTTP {http_status_text (resp .status ,resp .reason )}')
    def heartbeat_flow (self ,profile :DeviceProfile ,identity :Identity ,app_channel :str ,version :str ,cloud_guid :str )->str :
        with self .control_request_slot ('heartbeat'):
            value =build_report_common_value (profile ,identity .x_uid ,app_channel ,version ,'',current_time_ms ())
            value ['network_type']='WiFi'
            value ['guid']=cloud_guid 
            value ['other']=''
            body ={'key':'app_heartbeat','value':value }
            resp =self .generic_client .post_json (REPORT_SINGLE_URL ,fresh_headers (identity .headers ,'application/json','application/json',None ),body )
            status ,_text ,value =response_json (resp )
            if not 200 <=status <300 :
                raise YsptpError (f'heartbeat HTTP {status }')
            code =parse_result_code (value )
            if code is not None and code !=0 :
                raise YsptpError (f'heartbeat rejected code={code }')
            return ''if code is None else str (code )
    def index_flow (self ,client :HttpClient ,identity :Identity ,app_channel :str )->None :
        body ={'channel':app_channel ,'source':'application'}
        with self .control_request_slot ('index'):
            resp =client .post_json (INDEX_URL ,fresh_headers (identity .headers ,'application/json','application/json',None ),body )
            if not 200 <=resp .status <300 :
                raise YsptpError (f'index HTTP {http_status_text (resp .status ,resp .reason )}')
    def warmup_flow (self ,client :HttpClient ,identity :Identity ,version :str )->None :
        appcommon =build_vdn_appcommon (version )
        with self .control_request_slot ('drm_config'):
            resp =client .post_form (DRM_CONFIG_URL ,fresh_headers (identity .headers ,'application/x-www-form-urlencoded',None ,None ),[('appcommon',appcommon )])
            if not 200 <=resp .status <300 :
                raise YsptpError (f'drm config HTTP {http_status_text (resp .status ,resp .reason )}')
        url =f'{VERSION_CONFIG_URL }?appcommon={form_urlencode_value (appcommon )}'
        with self .control_request_slot ('version_config'):
            headers =fresh_headers (identity .headers ,'',None ,None )
            headers .pop ('Content-Type',None )
            resp =client .get (url ,headers )
            if not 200 <=resp .status <300 :
                raise YsptpError (f'version config HTTP {http_status_text (resp .status ,resp .reason )}')
    def resolve_channel_once (self ,sess :AppSession ,channel :str ,live_id :str ,generation :int )->ChannelEntry :
        live01 =self .live_v1_01_flow (sess ,live_id )
        app_secret =self .live_v1_02_flow (sess )
        vdn =self .vdn_getstream_flow (sess .identity ,sess .version ,live01 .live_url ,app_secret )
        now =now_f64 ()
        playback_headers =default_cctv_playback_headers (sess .profile .android_id )
        playback_headers ['APPRANDOMSTR']=vdn .app_random_str 
        playback_headers ['APPSIGN']=vdn .app_sign 
        sess .linked_channels .add (channel )
        display_rate_name =live01 .rate_name or '高码率'
        if channel in ('cctv4k','cctv164k','cctv8k'):
            if '8K'in display_rate_name or display_rate_name in ('8K高清','8K超高清'):
                display_rate_name ='4K超高清'
        elif display_rate_name in ('8K高清','4K高清','8K超高清','4K超高清'):
            display_rate_name ='高码率'
        return ChannelEntry (channel =channel ,live_id =live_id ,final_url =vdn .final_url ,playback_headers =playback_headers ,android_id =sess .profile .android_id ,x_uid =sess .identity .x_uid ,rate =live01 .rate ,rate_name =display_rate_name ,raw_live_host =url_host (live01 .live_url ),final_host =url_host (vdn .final_url ),refreshed_at =now ,expires_at =now +float (self .args .cache_ttl ),generation =generation ,last_refresh_error ='',last_refresh_failed_at =0.0 ,session_generation =sess .generation )
    def live_v1_01_flow (self ,sess :AppSession ,live_id :str )->Live01Result :
        body ={'screenParam':sess .screen_param ,'rate':'','systemType':'ios','model':sess .cast_model ,'id':live_id ,'userId':DEFAULT_LIVE_USER_ID ,'clientSign':'cctvVideo','deviceId':{'serial':'','imei':'','android_id':''}}
        with self .control_request_slot ('live_v1_01'):
            resp =sess .client .post_json (LIVE_V1_01_URL ,fresh_headers (sess .identity .headers ,'application/json','application/json',None ),body )
        status ,text ,value =response_json (resp )
        if not 200 <=status <300 :
            raise YsptpError (f'live/v1/01 HTTP {status }: {text [:300 ]}')
        videos =None 
        if isinstance (value ,dict ):
            data =value .get ('data')
            if isinstance (data ,dict ):
                videos =data .get ('videoList')or data .get ('videos')
        if not isinstance (videos ,list ):
            raise YsptpError ('live/v1/01 missing videos')
        selected =None 
        fallback_10p =None 
        fallback =None 
        for item in videos :
            if not isinstance (item ,dict ):
                continue 
            url =item .get ('url')
            if not isinstance (url ,str )or not url :
                continue 
            if fallback is None :
                fallback =item 
            r =item .get ('rate')
            if r =='36p':
                selected =item 
                break 
            if r =='10p'and fallback_10p is None :
                fallback_10p =item 
        video =selected if selected is not None else (fallback_10p if fallback_10p is not None else fallback )
        if video is None :
            raise YsptpError ('live/v1/01 no usable URL')
        raw_url =video .get ('url','')
        if raw_url .startswith ('http://')or raw_url .startswith ('https://'):
            live_url =raw_url 
        else :
            live_url =aes_gcm_decrypt_b64 (raw_url ,sess .session_key )
        rate =video .get ('rate')
        rate_name =video .get ('rateName')
        return Live01Result (live_url =live_url ,rate =rate if isinstance (rate ,str )else '',rate_name =rate_name if isinstance (rate_name ,str )else '')
    def live_v1_02_flow (self ,sess :AppSession )->str :
        with self .control_request_slot ('live_v1_02'):
            encrypted_guid =aes_gcm_encrypt_b64 ('',sess .session_key )
            body ={'guid':encrypted_guid }
            resp =sess .client .post_json (LIVE_V1_02_URL ,fresh_headers (sess .identity .headers ,'application/json','application/json',None ),body )
        status ,text ,value =response_json (resp )
        if not 200 <=status <300 :
            raise YsptpError (f'live/v1/02 HTTP {status }: {text [:300 ]}')
        encrypted =None 
        if isinstance (value ,dict ):
            data =value .get ('data')
            if isinstance (data ,dict ):
                for key in ('appSecret','app_secret'):
                    v =data .get (key )
                    if isinstance (v ,str ):
                        encrypted =v 
                        break 
            if encrypted is None and isinstance (data ,str ):
                encrypted =data 
        if encrypted is None :
            raise YsptpError ('live/v1/02 missing appSecret')
        return aes_gcm_decrypt_b64 (encrypted ,sess .session_key )
    def vdn_getstream_flow (self ,identity :Identity ,version :str ,live_url :str ,app_secret :str )->VdnGetStreamResult :
        with self .control_request_slot ('vdn_getstream'):
            app_sign ,random_str =compute_vdn_code (app_secret ,None )
            headers =fresh_headers (identity .headers ,'application/x-www-form-urlencoded',None ,None )
            headers ['APPID']=AK 
            headers ['APPSIGN']=app_sign 
            headers ['APPRANDOMSTR']=random_str 
            appcommon =build_vdn_appcommon (version )
            resp =self .generic_client .post_form (VDN_GETSTREAM_URL ,headers ,[('appcommon',appcommon ),('url',live_url )])
        status ,text ,value =response_json (resp )
        if not 200 <=status <300 :
            raise YsptpError (f'VDN HTTP {status }: {text [:300 ]}')
        if isinstance (value ,dict ):
            succeed =value .get ('succeed')
            succeed_str =succeed .strip ('"')if isinstance (succeed ,str )else json .dumps (succeed ,separators =(',',':'),ensure_ascii =False ).strip ('"')if succeed is not None else ''
            if succeed_str =='1':
                url =value .get ('url')
                if isinstance (url ,str ):
                    return VdnGetStreamResult (final_url =url ,app_sign =app_sign ,app_random_str =random_str )
        raise YsptpError (f'VDN did not return final URL: {text [:400 ]}')
    def send_heartbeat (self )->None :
        if not self .control_lock .acquire (blocking =False ):
            return 
        try :
            with self .state_lock :
                slots =list (self .state .sessions .keys ())
            if not slots :
                return 
            for slot in slots :
                try :
                    with self .state_lock :
                        s_curr =self .state .sessions .get (slot )
                    if s_curr is None :
                        continue 
                    self .evict_idle_links (s_curr ,LINK_IDLE_TIMEOUT )
                    rem_ttl =self .app_session_ttl_remaining (s_curr )
                    if not self .app_session_fresh (s_curr )or (rem_ttl is not None and rem_ttl <=300.0 ):
                        s_curr =self .ensure_slot_session (slot )
                        continue 
                    with self .state_lock :
                        wait =float (self .args .refresh_interval )-(now_f64 ()-self .state .last_business_end_at )
                    if wait >0.0 :
                        time .sleep (wait )
                    code =self .heartbeat_flow (s_curr .profile ,s_curr .identity ,'dangbei',s_curr .version ,s_curr .cloud_guid )
                    with self .state_lock :
                        self .state .last_business_end_at =now_f64 ()
                        s_curr .last_heartbeat_at =now_f64 ()
                        s_curr .heartbeat_count +=1 
                        s_curr .last_heartbeat_result =code 
                        s_curr .last_heartbeat_error =''
                except YsptpError as err :
                    err_text =str (err )
                    with self .state_lock :
                        s_curr =self .state .sessions .get (slot )
                        if s_curr is not None :
                            s_curr .last_heartbeat_error =err_text 
                        self .state .last_error =f'heartbeat failed on slot {slot }: {err_text }'
                        self .state .last_error_at =now_f64 ()
                        if is_session_invalidating_error (err_text )or 'heartbeat rejected'in err_text :
                            self .state .sessions .pop (slot ,None )
                except Exception :
                    pass 
            set_resolver_ready (True )
        finally :
            self .control_lock .release ()
    def proxy_playlist_ts_urls (self ,playlist :str ,proxy_origin :str ,proxy_prefix =None )->str :
        origin =(proxy_prefix or proxy_origin ).rstrip ('/')
        proxy_query ='/proxy?ts='if proxy_prefix is not None else '/proxy.ts?='
        out =[]
        for line in _rs_lines (playlist ):
            stripped =line .strip ()
            if not stripped or stripped .startswith ('#'):
                out .append (line )
            elif is_ts_url (stripped ):
                encoded =base64 .urlsafe_b64encode (stripped .encode ('utf-8')).rstrip (b'=')
                out .append (f"{origin }{proxy_query }{encoded .decode ('ascii')}")
            else :
                out .append (line )
        return ''.join ((ln +'\n'for ln in out ))
    def playback_headers_for_ts_url (self ,real_url :str )->dict :
        try :
            parsed =urllib .parse .urlsplit (real_url )
        except ValueError as e :
            raise YsptpError (f'invalid proxy ts URL: {e }')
        host =parsed .hostname 
        if not host :
            raise YsptpError ('proxy ts URL missing host')
        ts_path =parsed .path 
        same_host_headers =None 
        with self .state_lock :
            is_redirected_edge =host .lower ()in self .state .allowed_ts_hosts 
            for entry in self .state .cache .values ():
                if entry_missing_signed_playback_headers (entry ):
                    continue 
                entry_host =entry .final_host or url_host (entry .final_url )
                if entry_host .lower ()!=host .lower ():
                    continue 
                headers =cctv_playback_headers_for_entry (entry )
                if ts_path_matches_final_url (ts_path ,entry .final_url ):
                    return headers 
                if same_host_headers is None :
                    same_host_headers =headers 
        if same_host_headers is not None :
            return same_host_headers 
        if live_playback_host_needs_signed_headers (host ):
            raise YsptpError (f'missing cached signed playback headers for {host }')
        if is_redirected_edge :
            return {'User-Agent':'cctv_app_tv'}
        uid =current_cctv_android_id (self )
        return default_cctv_playback_headers (uid )
    def invalidate_ts_url (self ,real_url :str )->None :
        host =(urllib .parse .urlsplit (real_url ).hostname or '').lower ()
        if not host :
            return 
        now =now_f64 ()
        with self .state_lock :
            for ch_name ,entry in list (self .state .cache .items ()):
                entry_host =(entry .final_host or url_host (entry .final_url )).lower ()
                if entry_host ==host or host in self .state .allowed_ts_hosts :
                    self .state .playlist_cache .pop (ch_name ,None )
                    if entry_host ==host and (now -entry .refreshed_at >=5.0 ):
                        self .state .cache .pop (ch_name ,None )
    def fetch_playlist (self ,entry :ChannelEntry ,proxy_origin :str ,proxy_prefix =None ):
        now =now_f64 ()
        with self .state_lock :
            probe =inspect_playlist_cache (self .state .playlist_cache .get (entry .channel ),entry ,proxy_origin ,proxy_prefix ,now )
            if probe .state =='hit':
                cached =self .state .playlist_cache [entry .channel ]
                return (cached .body ,cached .content_type ,probe )
        with self .playlist_locks_lock :
            lock =self .playlist_locks .get (entry .channel )
            if lock is None :
                lock =threading .Lock ()
                self .playlist_locks [entry .channel ]=lock 
        with lock :
            now =now_f64 ()
            with self .state_lock :
                probe =inspect_playlist_cache (self .state .playlist_cache .get (entry .channel ),entry ,proxy_origin ,proxy_prefix ,now )
                if probe .state =='hit':
                    cached =self .state .playlist_cache [entry .channel ]
                    return (cached .body ,cached .content_type ,probe )
                miss_probe =probe 
            playback_headers =cctv_playback_headers_for_entry (entry )
            with self .state_lock :
                need_seg_verify =entry .final_url not in self .state .verified_final_urls 
            probe_box =[None ,None ]
            def _probe_work ():
                try :
                    st ,ct ,tx =fetch_playlist_http1 (entry .final_url ,playback_headers )
                    if not 200 <=st <300 :
                        probe_box [1 ]=YsptpError (f'upstream m3u8 HTTP {st }: {tx [:300 ]}')
                        return 
                    t_urls =[ln .strip ()for ln in _rs_lines (tx )if is_ts_url (ln .strip ())]
                    if t_urls and need_seg_verify :
                        _verify_device_ts_segment (t_urls [0 ],playback_headers ,urllib .parse .urlsplit (entry .final_url )[:2 ],cache_full =(len (t_urls )==1 ))
                    probe_box [0 ]=(st ,ct ,tx ,t_urls )
                except Exception as ex :
                    probe_box [1 ]=ex if isinstance (ex ,YsptpError )else YsptpError (str (ex ))
            pt =threading .Thread (target =_probe_work ,daemon =True )
            pt .start ()
            pt .join (timeout =5.0 )
            if pt .is_alive ():
                probe_box [1 ]=YsptpError ('operation timed out: upstream media probe deadline exceeded')
            if probe_box [1 ]is not None :
                err =probe_box [1 ]
                self .record_recoverable_error (str (err ))
                if 'upstream segment'not in str (err ):
                    with self .state_lock :
                        cached =self .state .playlist_cache .get (entry .channel )
                    if cached and (now_f64 ()-cached .cached_at <20.0 ):
                        return (cached .body ,cached .content_type ,miss_probe )
                raise err 
            status ,content_type ,text ,ts_urls =probe_box [0 ]
            if ts_urls :
                with self .state_lock :
                    for tu in ts_urls :
                        th =(urllib .parse .urlsplit (tu ).hostname or '').lower ()
                        if th and not _is_loopback_or_private_host (th ):
                            if len (self .state .allowed_ts_hosts )>=64 and th not in self .state .allowed_ts_hosts :
                                self .state .allowed_ts_hosts .clear ()
                            self .state .allowed_ts_hosts .add (th )
                    if need_seg_verify :
                        if len (self .state .verified_final_urls )>=128 :
                            self .state .verified_final_urls .clear ()
                        self .state .verified_final_urls .add (entry .final_url )
            self .clear_recoverable_error_count ()
            body =self .proxy_playlist_ts_urls (text ,proxy_origin ,proxy_prefix )
            if float (self .args .playlist_cache_ttl )>0.0 :
                now =now_f64 ()
                cached =PlaylistCacheEntry (body =body ,content_type =content_type ,cached_at =now ,expires_at =now +float (self .args .playlist_cache_ttl ),final_url =entry .final_url ,android_id =entry .android_id ,proxy_origin =proxy_origin ,proxy_prefix =proxy_prefix or '')
                with self .state_lock :
                    self .state .playlist_cache [entry .channel ]=cached 
            return (body ,content_type ,miss_probe )
    def fetch_channel_playlist (self ,channel :str ,host_header :str ,proto :str ='http',bypass_debounce :bool =False )->str :
        with self .state_lock :
            self .state .channel_last_access [channel ]=now_f64 ()
        if not bypass_debounce and self .zap_debounced (channel ):
            log (f'[{channel }] 换台防抖: 先出 1080p, 停留后自动升码率',min_interval =10.0 )
            return None 
        host =host_header .strip ()if host_header else f'localhost:{server_port }'
        scheme =proto if proto in ('http','https')else 'http'
        proxy_origin =f'{scheme }://{host }'
        entry =self .ensure_channel (channel )
        for attempt in range (2 ):
            try :
                body ,_content_type ,_probe =self .fetch_playlist (entry ,proxy_origin )
                self .clear_channel_cooldown (channel )
                return body 
            except YsptpError as e :
                err_str =str (e )
                is_expiry ='HTTP 403'in err_str or 'HTTP 404'in err_str or 'HTTP 401'in err_str or 'upstream m3u8'in err_str or 'upstream segment'in err_str 
                if is_expiry and attempt ==0 and (now_f64 ()-entry .refreshed_at >=5.0 ):
                    log (f'[{channel }] 高码率播放地址已过期，正在极速重取新地址…',min_interval =4.0 )
                    with self .state_lock :
                        self .state .cache .pop (channel ,None )
                        self .state .playlist_cache .pop (channel ,None )
                    entry =self .ensure_channel (channel ,force =True )
                    continue 
                raise 
    def status_json (self )->dict :
        with self .state_lock :
            state_snapshot ={'refreshing_channel':self .state .refreshing_channel ,'last_business_end_at':self .state .last_business_end_at ,'last_error':self .state .last_error ,'identity_reset_error_count':self .state .identity_reset_error_count ,'identity_reset_count':self .state .identity_reset_count ,'last_identity_reset_at':self .state .last_identity_reset_at ,'last_identity_reset_reason':self .state .last_identity_reset_reason ,'ad_display':self .state .ad_display ,'generation':self .state .generation ,'session_generation':self .state .session_generation ,'cache':dict (self .state .cache ),'playlist_cache':dict (self .state .playlist_cache ),'background_refreshing':dict (self .state .background_refreshing ),'app_session':self .state .app_session }
        now =now_f64 ()
        if os .path .exists (self .args .device_json ):
            loaded ,existed =load_device_state (self .args .device_json )
            device_state ={'exists':existed ,'android_id':loaded .profile .android_id ,'mac':loaded .profile .mac ,'brand':loaded .profile .brand ,'model':loaded .profile .model ,'screen_param':loaded .screen_param ,'x_uid':loaded .x_uid ,'cloud_guid_present':bool (loaded .cloud_guid ),'registered_at':loaded .registered_at ,'updated_at':loaded .updated_at }
        else :
            device_state ={'exists':False }
        cache ={}
        for k ,v in state_snapshot ['cache'].items ():
            cache [k ]={'live_id':v .live_id ,'fresh':v .fresh (now ),'age_seconds':rust_round ((now -v .refreshed_at )*1000.0 )/1000.0 ,'expires_in_seconds':rust_round ((v .expires_at -now )*1000.0 )/1000.0 ,'rate':v .rate ,'rate_name':v .rate_name ,'final_host':v .final_host ,'generation':v .generation ,'session_generation':v .session_generation ,'last_refresh_error':v .last_refresh_error }
        playlist_cache ={}
        for k ,v in state_snapshot ['playlist_cache'].items ():
            playlist_cache [k ]={'fresh':now <v .expires_at ,'age_seconds':rust_round ((now -v .cached_at )*1000.0 )/1000.0 ,'expires_in_seconds':rust_round ((v .expires_at -now )*1000.0 )/1000.0 ,'bytes':len (v .body .encode ('utf-8')),'content_type':v .content_type ,'proxy_origin':v .proxy_origin ,'proxy_prefix':v .proxy_prefix }
        sess =state_snapshot ['app_session']
        if sess is not None :
            expires_in =float (self .args .session_ttl )-(now -sess .created_at )if float (self .args .session_ttl )>0.0 else None 
            app_session ={'active':True ,'generation':sess .generation ,'age_seconds':rust_round ((now -sess .created_at )*1000.0 )/1000.0 ,'fresh':self .app_session_fresh (sess ),'expires_in_seconds':expires_in ,'android_id':sess .profile .android_id ,'mac':sess .profile .mac ,'brand':sess .profile .brand ,'model':sess .profile .model ,'screen_param':sess .screen_param ,'cast_model':sess .cast_model ,'x_uid':sess .identity .x_uid ,'cloud_guid_present':bool (sess .cloud_guid ),'fingerprint_timestamp_ms':sess .identity .fingerprint_timestamp_ms ,'heartbeat_count':sess .heartbeat_count ,'last_heartbeat_age_seconds':rust_round ((now -sess .last_heartbeat_at )*1000.0 )/1000.0 ,'last_heartbeat_result':sess .last_heartbeat_result ,'last_heartbeat_error':sess .last_heartbeat_error }
        else :
            app_session ={'active':False ,'generation':state_snapshot ['session_generation']}
        rq =self .refresh_queue 
        with rq .cond :
            refresh_queue ={'limit':int (self .args .background_refresh_queue_limit ),'queued_depth':len (rq .queued ),'queued_channels':list (rq .queued ),'running_channel':rq .running_channel ,'running_age_seconds':rust_round ((now -rq .running_started_at )*1000.0 )/1000.0 if rq .running_started_at >0.0 else None ,'enqueued_total':rq .enqueued_total ,'dropped_total':rq .dropped_total ,'completed_total':rq .completed_total ,'failed_total':rq .failed_total ,'last_enqueued_age_seconds':rust_round ((now -rq .last_enqueued_at )*1000.0 )/1000.0 if rq .last_enqueued_at >0.0 else None ,'last_finished_age_seconds':rust_round ((now -rq .last_finished_at )*1000.0 )/1000.0 if rq .last_finished_at >0.0 else None ,'last_dropped_age_seconds':rust_round ((now -rq .last_dropped_at )*1000.0 )/1000.0 if rq .last_dropped_at >0.0 else None ,'last_drop_reason':rq .last_drop_reason }
        hq =self .http_queue 
        with hq .cond :
            http_queue ={'workers':max (1 ,int (self .args .http_workers )),'limit':int (self .args .http_queue_limit ),'queued_depth':len (hq .queued ),'active_workers':hq .active_workers ,'enqueued_total':hq .enqueued_total ,'rejected_total':hq .rejected_total ,'completed_total':hq .completed_total ,'panicked_total':hq .panicked_total ,'last_enqueued_age_seconds':rust_round ((now -hq .last_enqueued_at )*1000.0 )/1000.0 if hq .last_enqueued_at >0.0 else None ,'last_completed_age_seconds':rust_round ((now -hq .last_completed_at )*1000.0 )/1000.0 if hq .last_completed_at >0.0 else None ,'last_rejected_age_seconds':rust_round ((now -hq .last_rejected_at )*1000.0 )/1000.0 if hq .last_rejected_at >0.0 else None }
        return {'channels':[c for c ,_ in channels ()],'cache_ttl_seconds':float (self .args .cache_ttl ),'stale_while_refresh_ttl_seconds':float (self .args .stale_while_refresh_ttl ),'refresh_error_cooldown_seconds':float (self .args .refresh_error_cooldown ),'playlist_cache_ttl_seconds':float (self .args .playlist_cache_ttl ),'background_refresh_queue_limit':int (self .args .background_refresh_queue_limit ),'http_workers':max (1 ,int (self .args .http_workers )),'http_queue_limit':int (self .args .http_queue_limit ),'identity_reset_error_threshold':int (self .args .identity_reset_error_threshold ),'identity_reset_cooldown_seconds':float (self .args .identity_reset_cooldown ),'refresh_interval_seconds':float (self .args .refresh_interval ),'control_step_jitter_min_ms':int (self .args .control_step_jitter_min_ms ),'control_step_jitter_max_ms':int (self .args .control_step_jitter_max_ms ),'heartbeat_interval_seconds':float (self .args .heartbeat_interval ),'heartbeat_ttl_guard_seconds':float (self .args .heartbeat_ttl_guard ),'session_ttl_seconds':float (self .args .session_ttl ),'meta_json':self .args .meta_json ,'device_json':self .args .device_json ,'device_state':device_state ,'refreshing_channel':state_snapshot ['refreshing_channel'],'background_refreshing':list (state_snapshot ['background_refreshing'].keys ()),'background_refresh_queue':refresh_queue ,'http_queue':http_queue ,'generation':state_snapshot ['generation'],'app_session':app_session ,'last_business_end_at':state_snapshot ['last_business_end_at'],'last_error':state_snapshot ['last_error'],'identity_reset_error_count':state_snapshot ['identity_reset_error_count'],'identity_reset_count':state_snapshot ['identity_reset_count'],'last_identity_reset_at':state_snapshot ['last_identity_reset_at'],'last_identity_reset_reason':state_snapshot ['last_identity_reset_reason'],'ad_display':state_snapshot ['ad_display'],'device_profile_pool_size':len (DEVICE_PROFILE_POOL ),'cache':cache ,'playlist_cache':playlist_cache }
    def write_meta (self )->None :
        try :
            payload =self .status_json ()
            with self .state_lock :
                cache_detail ={k :dataclasses .asdict (v )for k ,v in self .state .cache .items ()}
            payload ['cache_detail']=cache_detail 
            payload ['session_detail_note']='Session secrets are intentionally not persisted for reuse; Python process keeps live session in memory only.'
            payload ['device_state_note']='Randomized TV device identity is persisted in device-state-rs.json after cloud registration succeeds; a new identity reset creates a new profile and MAC.'
            parent =os .path .dirname (os .path .abspath (self .args .meta_json ))
            if parent :
                os .makedirs (parent ,exist_ok =True )
            tmp_path =self .args .meta_json +f'.tmp.{os .getpid ()}.{threading .get_ident ()}.{secrets .token_hex (4 )}'
            with open (tmp_path ,'w',encoding ='utf-8')as f :
                f .write (json .dumps (payload ,indent =2 ,ensure_ascii =False ,sort_keys =True )+'\n')
                f .flush ()
                os .fsync (f .fileno ())
            os .replace (tmp_path ,self .args .meta_json )
        except Exception :
            try :
                if 'tmp_path'in locals ()and os .path .exists (tmp_path ):
                    os .remove (tmp_path )
            except OSError :
                pass 
def load_cache (path :str )->dict :
    try :
        with open (path ,encoding ='utf-8')as f :
            value =json .load (f )
    except (OSError ,ValueError ):
        return {}
    detail =value .get ('cache_detail')if isinstance (value ,dict )else None 
    if not isinstance (detail ,dict ):
        return {}
    try :
        return {k :ChannelEntry .from_dict (v )for k ,v in detail .items ()if isinstance (v ,dict )}
    except (ValueError ,TypeError ):
        return {}
def _playback_request_headers (playback_headers :dict ,extra :dict |None =None )->dict :
    headers ={}
    for key in ('UID','APPID','APPRANDOMSTR','Referer','User-Agent','APPSIGN'):
        value =playback_headers .get (key )
        if value is not None and str (value ).strip ():
            headers [key ]=header_value_clean (str (value ))
    headers ['Accept']='*/*'
    headers ['Accept-Encoding']='identity'
    headers ['Connection']='close'
    if extra :
        headers .update (extra )
    return headers 
def highest_muxed_variant(playlist):
    lines = [s.strip() for s in playlist.splitlines() if s.strip()]
    if any(s.startswith('#EXT-X-MEDIA:') and 'URI="' in s for s in lines):
        return None
    variants = []
    for tag, uri in zip(lines, lines[1:]):
        if tag.startswith('#EXT-X-STREAM-INF:') and not uri.startswith('#'):
            bandwidth = re.search(r'(?:^|,)BANDWIDTH=(\d+)(?:,|$)', tag.partition(':')[2])
            variants.append((int(bandwidth[1]) if bandwidth else 0, uri))
    return max(variants, key=lambda item: item[0])[1] if variants else None


class MediaRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


media_opener = urllib.request.build_opener(MediaRedirectHandler())
loopback_media_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), MediaRedirectHandler())


def open_media(url, headers, *, method="GET", timeout=20):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise YsptpError("invalid media URL")
    req = urllib.request.Request(url, headers=headers, method=method)
    try:
        opener = loopback_media_opener if parts.hostname in ('127.0.0.1', 'localhost', '::1') else media_opener
        return opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as response:
        return response


def _is_loopback_or_private_host (host :str )->bool :
    h =(host or '').strip ().lower ()
    if not h or h in ('localhost','127.0.0.1','::1')or h .endswith ('.localhost'):
        return True 
    try :
        ip =ipaddress .ip_address (h )
        return bool (ip .is_private or ip .is_loopback or ip .is_link_local or ip .is_multicast or ip .is_reserved or ip .is_unspecified )
    except ValueError :
        return False 
def _is_public_global_ip (host :str )->bool :
    h =(host or '').strip ().lower ()
    try :
        ip =ipaddress .ip_address (h )
        return bool (ip .is_global and not (ip .is_private or ip .is_loopback or ip .is_link_local or ip .is_multicast or ip .is_reserved or ip .is_unspecified ))
    except ValueError :
        return False 
def _is_safe_public_redirect_target (target :str )->bool :
    try :
        parsed =urllib .parse .urlsplit (target )
    except ValueError :
        return False 
    if parsed .scheme not in ('http','https'):
        return False 
    host =(parsed .hostname or '').strip ().lower ()
    if not host or _is_loopback_or_private_host (host ):
        return False 
    if _is_public_global_ip (host ):
        return True 
    try :
        infos =socket .getaddrinfo (host ,None ,type =socket .SOCK_STREAM )
    except OSError :
        return False 
    return bool (infos )and all ((_is_public_global_ip (info [4 ][0 ])for info in infos if info and len (info )>=5 and info [4 ]))
def _verify_device_ts_segment (seg_url :str ,playback_headers :dict ,orig_origin :tuple ,cache_full :bool =False )->None :
    extra =None if cache_full else {'Range':'bytes=0-4095'}
    base_headers =_playback_request_headers (playback_headers ,extra )
    orig_host =(urllib .parse .urlsplit (f'{orig_origin [0 ]}://{orig_origin [1 ]}').hostname or '').lower ()if len (orig_origin )==2 and orig_origin [0 ]else ''
    orig_local =_is_loopback_or_private_host (orig_host )if orig_host else False 
    current_url =seg_url 
    for _ in range (4 ):
        cur_parts =urllib .parse .urlsplit (current_url )
        cur_host =(cur_parts .hostname or '').lower ()
        if not orig_local and _is_loopback_or_private_host (cur_host ):
            raise YsptpError (f'connection refused: upstream segment redirected to {cur_host }')
        if cur_parts [:2 ]==orig_origin or live_playback_host_needs_signed_headers (cur_host ):
            req_headers =base_headers 
        else :
            req_headers ={k :v for k ,v in base_headers .items ()if k in ('Accept','Accept-Encoding','Connection','User-Agent','Range')}
        try :
            with open_media (current_url ,req_headers ,method ='GET',timeout =(5.0 if cache_full else 2.5 ))as resp :
                st =resp .status 
                loc =resp .headers .get ('Location')if st in (301 ,302 ,303 ,307 ,308 )else None 
                if loc :
                    current_url =urllib .parse .urljoin (current_url ,loc )
                    continue 
                ctype =resp .headers .get ('Content-Type','video/mp2t')
                data =resp .read (35 *1024 *1024 +1 )if cache_full else resp .read (4096 )
        except (OSError ,http .client .HTTPException )as exc :
            raise YsptpError (_normalize_network_error (exc ))from exc 
        if not 200 <=st <300 :
            raise YsptpError (f'upstream segment HTTP {st }')
        if not data or (current_url .lower ().split ('?',1 )[0 ].endswith ('.ts')and data [0 ]!=0x47 ):
            raise YsptpError ('upstream segment invalid payload')
        if cache_full and st ==200 and len (data )<=35 *1024 *1024 :
            global_ts_cache .set (seg_url ,data ,{'Content-Type':ctype ,'Content-Length':str (len (data ))})
        return 
    raise YsptpError ('upstream segment too many redirects')
def fetch_playlist_http1 (final_url :str ,playback_headers :dict ):
    current_url =final_url 
    variant_request = False
    original_origin = urllib.parse.urlsplit(final_url)[:2]
    allowed_origins = {original_origin}
    orig_host = (urllib.parse.urlsplit(final_url).hostname or '').lower()
    orig_local = _is_loopback_or_private_host(orig_host) if orig_host else False
    for _ in range (4 ):
        try :
            parts =urllib .parse .urlsplit (current_url )
        except ValueError as e :
            raise YsptpError (f'invalid final URL: {e }')
        if parts .scheme not in ('http','https'):
            raise YsptpError (f'manual playlist fetch currently expects http or https URL, got {parts .scheme }')
        cur_host = (parts.hostname or '').lower()
        if not orig_local and _is_loopback_or_private_host(cur_host):
            raise YsptpError(f'connection refused: upstream m3u8 redirected to {cur_host}')
        if variant_request and parts[:2] not in allowed_origins and not _is_safe_engine_proxy_url(current_url):
            raise YsptpError('unexpected variant playlist host')
        headers = _playback_request_headers(playback_headers)
        if parts[:2] != original_origin:
            headers = {k: v for k, v in headers.items() if k in ('Accept', 'Accept-Encoding', 'Connection', 'User-Agent')}
        try:
            with open_media(current_url, headers, timeout=3.0) as response:
                status = response.status
                loc = response.headers.get('Location')
                content_type = response.headers.get('Content-Type', 'application/vnd.apple.mpegurl')
                body = response.read()
        except (OSError, http.client.HTTPException) as exc:
            raise YsptpError(_normalize_network_error(exc)) from exc
        if status in (301 ,302 ,303 ,307 ,308 )and loc :
            current_url =urllib .parse .urljoin (current_url ,loc )
            next_parts =urllib .parse .urlsplit (current_url )
            next_host =(next_parts .hostname or '').lower ()
            if orig_local or not _is_loopback_or_private_host (next_host ):
                allowed_origins .add (next_parts [:2 ])
            continue 
        text = body.decode('utf-8', errors='replace')
        if 200 <= status < 300:
            if '#EXT-X-STREAM-INF:' in text:
                variant = highest_muxed_variant(text)
                child = urllib.parse.urljoin(current_url, variant) if variant else ''
                if child and (urllib.parse.urlsplit(child)[:2] == parts[:2] or _is_safe_engine_proxy_url(child)):
                    allowed_origins.add(parts[:2])
                    current_url = child
                    variant_request = True
                    continue
            text = rewrite_playlist_urls(text, current_url)
        return status, content_type, text
    raise YsptpError ('too many redirects or nested variants fetching playlist')
def query_param (url :str ,name :str ):
    if '?'not in url :
        return None 
    _ ,query =url .split ('?',1 )
    for pair in query .split ('&'):
        key ,_ ,value =pair .partition ('=')
        if key ==name :
            return value 
    return None 
def proxy_ts_token (url :str ):
    if '?'not in url :
        return None 
    _ ,query =url .split ('?',1 )
    if query .startswith ('='):
        token =query [1 :]
        return token or None 
    token =query_param (url ,'ts')
    if token :
        return token 
    token =query_param (url ,'url')
    if token :
        return token 
    if query and '='not in query :
        return query 
    return None 
def decode_proxy_ts_url (token :str )->str :
    padded =token +'='*(-len (token )%4 )
    try :
        raw =base64 .urlsafe_b64decode (padded .encode ('ascii'))
    except (binascii .Error ,ValueError )as e :
        raise YsptpError (f'invalid proxy ts token: {e }')
    try :
        value =raw .decode ('utf-8')
    except UnicodeDecodeError as e :
        raise YsptpError (f'proxy ts token is not UTF-8: {e }')
    try :
        parsed =urllib .parse .urlsplit (value )
    except ValueError as e :
        raise YsptpError (f'proxy ts token is not a URL: {e }')
    if parsed .scheme not in ('http','https'):
        raise YsptpError (f'proxy ts currently requires http or https URL, got {parsed .scheme }')
    if not parsed .path .lower ().endswith ('.ts'):
        raise YsptpError ('proxy ts URL is not a .ts segment')
    return value 
def current_cctv_android_id (resolver :Resolver )->str :
    if os .path .exists (resolver .args .device_json ):
        loaded ,_ =load_device_state (resolver .args .device_json )
        if loaded .profile .android_id :
            return loaded .profile .android_id 
    with resolver .state_lock :
        sess =resolver .state .app_session 
        if sess is not None and sess .profile .android_id :
            return sess .profile .android_id 
        for entry in resolver .state .cache .values ():
            if entry .android_id :
                return entry .android_id 
    raise YsptpError ('missing cctv android_id')
def resolve_paths (args :argparse .Namespace )->None :
    d =binary_dir ()
    if not args .meta_json .strip ():
        args .meta_json =os .path .join (d ,'proxy-cache-state-rs.json')
    if not args .device_json .strip ():
        args .device_json =os .path .join (d ,'device-state-rs.json')

def _is_socket_closed (sock )->bool :
    if sock is None :
        return True
    try :
        fd =sock .fileno ()
        if fd <0 :
            return True
        rlist ,_ ,_ =select .select ([sock ],[],[],0.0 )
        if not rlist :
            return False
        flags =socket .MSG_PEEK |getattr (socket ,'MSG_DONTWAIT',0 )
        data =sock .recv (1 ,flags )
        return len (data )==0
    except BlockingIOError :
        return False
    except (ConnectionError ,OSError ,ValueError ):
        return True

_CK_PLATFORM =4330403 
_CK_APPVER ='V8.22.1035.3031'
_CK_TEA =bytes .fromhex ('59b2f7cf725ef43c34fdd7c123411ed3')
_CK_GTEA =bytes .fromhex ('110DBEC10C23E7D2E56A1CAD6914EF1B')
_CK_XOR =bytes ([132 ,46 ,237 ,8 ,240 ,102 ,230 ,234 ,72 ,180 ,202 ,169 ,145 ,237 ,111 ,243 ])
_CK_GXOR =bytes ([179 ,201 ,83 ,160 ,105 ,19 ,173 ,77 ])
def _u32 (v ):
    return v &4294967295 
def _tea_blk (blk ,key ):
    y ,z =struct .unpack ('>2I',blk )
    k =struct .unpack ('>4I',key )
    s =0 
    for _ in range (16 ):
        s =_u32 (s +2654435769 )
        y =_u32 (y +_u32 (_u32 (_u32 (z <<4 )+k [0 ])^_u32 (z +s )^_u32 ((z >>5 )+k [1 ])))
        z =_u32 (z +_u32 (_u32 (_u32 (y <<4 )+k [2 ])^_u32 (y +s )^_u32 ((y >>5 )+k [3 ])))
    return struct .pack ('>2I',y ,z )
def _cksum (buf ):
    v =0 
    for b in buf :
        v =131 *v +b &2147483647 
    return v 
def _tea_pkt (data ,key ):
    pad =(8 -(len (data )+10 )%8 )%8 
    plain =bytes ([os .urandom (1 )[0 ]&248 |pad ])+os .urandom (pad )+os .urandom (2 )+data +bytes (7 )
    out ,pp ,pc =(b'',bytes (8 ),bytes (8 ))
    for off in range (0 ,len (plain ),8 ):
        mixed =bytes ((a ^b for a ,b in zip (plain [off :off +8 ],pc )))
        enc =_tea_blk (mixed ,key )
        cipher =bytes ((a ^b for a ,b in zip (enc ,pp )))
        out +=cipher 
        pp ,pc =(mixed ,cipher )
    return out 
def _lp (s ):
    d =s .encode ()if isinstance (s ,str )else s 
    return struct .pack ('>H',len (d ))+d 
def _ck_guard (ts ,guid ):
    def tail (v ):
        t =str (v )
        return t [-5 :]if len (t )>=5 else ''
    body =struct .pack ('>I',ts )+_lp (tail (guid ))+_lp (tail ('null'))+_lp (tail ('null'))+_lp ('-1')
    plain =_lp (body )
    enc =_tea_pkt (plain ,_CK_GTEA )+struct .pack ('>I',_cksum (plain ))
    enc =bytes ((a ^_CK_GXOR [i &7 ]for i ,a in enumerate (enc )))
    return enc .hex ().upper ()
def _ckey (channel_id ):
    ts =int (time .time ())
    guid =os .urandom (16 ).hex ()
    guard =_ck_guard (ts ,guid )
    uid =os .urandom (4 ).hex ().upper ()
    body =bytes .fromhex ('0000004200000004000004d2')+struct .pack ('>I',_CK_PLATFORM )+struct .pack ('>I',0 )+struct .pack ('>I',ts )+_lp ('dcgh')+_lp ('_zj1A5Gh6QYcxWjIUGos2w==')+_lp (_CK_APPVER )+_lp (str (channel_id ))+_lp (guid )+struct .pack ('>I',1 )+struct .pack ('>I',1 )+_lp (uid )+_lp ('nil')+_lp ('57eab0c4-2c58-44c6-8ae9-dd2757525dc5')+_lp ('nil')+_lp ('v0.1.000')+_lp ('com.cctv.yangshipin.app.iphone')+_lp (str (_CK_PLATFORM ))+_lp ('ex_json_bus')+_lp ('ex_json_vs')+_lp (guard )
    pkt =bytearray (struct .pack ('>H',len (body ))+body )
    pkt [18 :22 ]=struct .pack ('>I',_cksum (bytes (pkt )))
    pkt =bytes (pkt )
    enc =_tea_pkt (pkt ,_CK_TEA )+struct .pack ('>I',_cksum (pkt ))
    enc =bytes ((a ^_CK_XOR [i &15 ]for i ,a in enumerate (enc )))
    b64 =base64 .b64encode (enc ).decode ().replace ('+','_').replace ('/','-').rstrip ('=')
    return {'cKey':'--01'+b64 ,'guid':guid ,'ts':ts ,'flowId':'%s_%d'%(uuid .uuid4 ().hex .upper (),_CK_PLATFORM )}
_BK_H264 =base64 .b64encode (b'H(30:1080,60:1080|30:1080,60:1080)').decode ()
def _is_valid_bk_url (u :str )->bool :
    try :
        parsed =urllib .parse .urlsplit (u )
    except ValueError :
        return False 
    if parsed .scheme not in ('http','https'):
        return False 
    h =(parsed .hostname or '').lower ()
    return any (h ==s or h .endswith ('.'+s )for s in ('cctv.cn','cctv.com','cctvpic.com','citvc.com','yangshipin.cn','cntv.cn','cntv.com'))
def _unpack_bk_playurls (res )->tuple [list [str ],dict ]:
    if isinstance (res ,tuple )and len (res )==2 :
        return list (res [0 ]),dict (res [1 ]or {})
    return list (res ),{}
def bk_playurls (channel_id ,live_pid ,defn ='fhd',wait_limit :bool =True ,playbacktime :int =0 ):
    if wait_limit :
        global_flow_limiter .wait_slot ()
    else :
        time .sleep (0.03 )
    t =_ckey (channel_id )
    q =urllib .parse .urlencode ({'atime':'120','livepid':live_pid ,'cnlid':channel_id ,'appVer':_CK_APPVER ,'app_version':'300090','caplv':'1','cmd':'2','defn':defn ,'device':'iPhone','encryptVer':'4.2','getpreviewinfo':'0','hevclv':'0','lang':'zh-Hans_CN','livequeue':'0','logintype':'1','nettype':'1','newnettype':'1','newplatform':str (_CK_PLATFORM ),'platform':str (_CK_PLATFORM ),'sdtfrom':'v3021','spacode':'23','spaudio':'1','spdemuxer':'6','spdrm':'2','spdynamicrange':'1','spflv':'1','spflvaudio':'1','sphdrfps':'60','sphttps':'1','spvcode':_BK_H264 ,'spvideo':'4','stream':'1','system':'1','sysver':'ios18.2.1','uhd_flag':'0','cKey':t ['cKey'],'guid':t ['guid'],'fntick':str (t ['ts']),'flowid':t ['flowId'],'playbacktime':str (int (playbacktime ))})
    api_url ='https://bkliveinfo.ysp.cctv.cn/?'+q 
    raw_body =b''
    for api_try in range (2 ):
        try :
            if _bk_http_open is _ORIG_BK_HTTP_OPEN :
                _st ,_hdrs ,_fu ,raw_body =_bk_http_open (api_url ,{'User-Agent':'qqlive'},'application/json','GET',timeout =5.0 )
            else :
                req =urllib .request .Request (api_url ,headers ={'User-Agent':'qqlive','Accept':'application/json'})
                with urllib .request .urlopen (req ,timeout =5.0 )as r :
                    raw_body =r .read ()
            break 
        except (http .client .HTTPException ,OSError ):
            if api_try ==0 and urllib .request .urlopen is _ORIG_URLOPEN :
                time .sleep (0.1 )
                continue 
            raise 
    p =json .loads (raw_body .decode ('utf-8','replace'))
    if int (p .get ('iretcode',-1 ))!=0 :
        raise RuntimeError ('iretcode=%s %s'%(p .get ('iretcode'),p .get ('errinfo','')))
    urls =[]
    if p .get ('playurl'):
        urls .append (p ['playurl'])
    bu =p .get ('backurl_list')or p .get ('backurlList')or p .get ('backurl')
    if isinstance (bu ,list ):
        for it in bu :
            urls .append (it if isinstance (it ,str )else it .get ('url')or it .get ('playurl')or '')
    elif isinstance (bu ,str ):
        urls +=[x for x in re .split ('[;,]',bu )if x .strip ()]
    urls =[u for u in dict .fromkeys (urls )if u and _is_valid_bk_url (u )]
    if not urls :
        raise RuntimeError ('no playurl')
    headers ={}
    supplied =p .get ('http_header')
    if isinstance (supplied ,dict ):
        for key ,value in supplied .items ():
            if key .lower ()not in ('uid','user-agent')or not isinstance (value ,str ):
                continue 
            if value and value .isascii ()and value .isprintable ():
                headers [key ]=header_value_clean (value )
    return urls ,headers 
_ORIG_BK_PLAYURLS =bk_playurls 
def bk_request (url :str ,headers :dict |None =None ,accept :str ='*/*',method :str ='GET')->urllib .request .Request :
    req =urllib .request .Request (url ,method =method ,headers ={
    'User-Agent':'qqlive',
    'Referer':'https://live.cctv.cn/',
    'Accept':accept ,
    })
    if headers and url .startswith ('https://')and _is_valid_bk_url (url ):
        for key ,value in headers .items ():
            req .remove_header (key .capitalize ())
            req .add_unredirected_header (key ,value )
    return req 
_dns_cache :dict [tuple [str ,int ],tuple [float ,list ]]={}
_dns_cache_lock =threading .Lock ()
def _dns_resolve_cached (host :str ,port :int )->list :
    key =((host or '').lower (),int (port ))
    now_m =time .monotonic ()
    with _dns_cache_lock :
        cached =_dns_cache .get (key )
        if cached and now_m <cached [0 ]and cached [1 ]:
            return list (cached [1 ])
    raw =socket .getaddrinfo (host ,port ,0 ,socket .SOCK_STREAM )
    if not raw :
        return []
    ordered =sorted (raw ,key =lambda r :0 if r [0 ]==socket .AF_INET else 1 )
    with _dns_cache_lock :
        if len (_dns_cache )>=256 :
            _dns_cache .clear ()
        _dns_cache [key ]=(time .monotonic ()+60.0 ,ordered )
    return list (ordered )
def _dns_rotate_failed (host :str ,port :int ,failed_res )->None :
    key =((host or '').lower (),int (port ))
    with _dns_cache_lock :
        cached =_dns_cache .get (key )
        if cached and len (cached [1 ])>1 and failed_res in cached [1 ]:
            rest =[r for r in cached [1 ]if r !=failed_res ]+[failed_res ]
            _dns_cache [key ]=(cached [0 ],rest )
def _create_bounded_socket (host :str ,port :int ,timeout :float |None ,source_address =None ):
    if timeout is None or timeout <=0 :
        return socket .create_connection ((host ,port ),timeout ,source_address )
    deadline =time .monotonic ()+float (timeout )
    addrs =_dns_resolve_cached (host ,port )
    if not addrs :
        raise OSError ('getaddrinfo returns an empty list')
    last_err =None 
    per_try_cap =max (1.2 ,float (timeout )/min (len (addrs ),2 ))
    for idx ,res in enumerate (addrs ):
        rem =deadline -time .monotonic ()
        if rem <=0.05 and idx >0 :
            break 
        af ,socktype ,proto ,_canon ,sa =res 
        sock =None 
        try :
            sock =socket .socket (af ,socktype ,proto )
            sock .settimeout (max (0.2 ,min (rem ,per_try_cap if idx <len (addrs )-1 else rem )))
            if source_address :
                sock .bind (source_address )
            sock .connect (sa )
            sock .settimeout (float (timeout ))
            return sock 
        except OSError as exc :
            last_err =exc 
            _dns_rotate_failed (host ,port ,res )
            if sock is not None :
                try :
                    sock .close ()
                except Exception :
                    pass 
    if last_err is not None :
        raise last_err 
    raise TimeoutError ('timed out')
class _BoundedHTTPConnection (http .client .HTTPConnection ):
    def connect (self ):
        self .sock =_create_bounded_socket (self .host ,self .port ,self .timeout ,self .source_address )
        if self ._tunnel_host :
            self ._tunnel ()
class _BoundedHTTPSConnection (http .client .HTTPSConnection ):
    def connect (self ):
        self .sock =_create_bounded_socket (self .host ,self .port ,self .timeout ,self .source_address )
        if self ._tunnel_host :
            server_hostname =self ._tunnel_host 
            self ._tunnel ()
        else :
            server_hostname =self .host 
        if self .timeout is not None and self .timeout >0 :
            self .sock .settimeout (max (0.8 ,min (float (self .timeout ),4.0 )))
        self .sock =self ._context .wrap_socket (self .sock ,server_hostname =server_hostname )
        if self .timeout is not None and self .timeout >0 :
            self .sock .settimeout (float (self .timeout ))
class _BKConnPool :
    def __init__ (self ,max_per_origin :int =2 ,ttl :float =25.0 ,max_keys :int =32 ):
        self ._max =max_per_origin 
        self ._ttl =ttl 
        self ._max_keys =max_keys 
        self ._lock =threading .Lock ()
        self ._idle :collections .OrderedDict [tuple [str ,str ,int ,str ],list ]=collections .OrderedDict ()
        self ._ssl_ctx =ssl .create_default_context ()
    def acquire (self ,scheme :str ,host :str ,port :int ,timeout :float ,uid :str =''):
        key =(scheme ,host .lower (),port ,uid )
        now =time .monotonic ()
        stale =[]
        conn =None 
        with self ._lock :
            bucket =self ._idle .get (key )
            if bucket :
                while bucket :
                    c ,exp =bucket .pop ()
                    if now <exp and c .sock is not None :
                        conn =c 
                        break 
                    stale .append (c )
                if not bucket :
                    self ._idle .pop (key ,None )
        for c in stale :
            try :
                c .close ()
            except Exception :
                pass 
        if conn is not None :
            if conn .sock is not None :
                conn .sock .settimeout (timeout )
            return conn ,True 
        if scheme =='https':
            return _BoundedHTTPSConnection (host ,port ,timeout =timeout ,context =self ._ssl_ctx ),False 
        return _BoundedHTTPConnection (host ,port ,timeout =timeout ),False 
    def release (self ,scheme :str ,host :str ,port :int ,conn ,uid :str ='')->None :
        if conn is None or conn .sock is None :
            try :
                if conn is not None :
                    conn .close ()
            except Exception :
                pass 
            return 
        key =(scheme ,host .lower (),port ,uid )
        drops =[]
        with self ._lock :
            bucket =self ._idle .get (key )
            if bucket is None :
                while len (self ._idle )>=self ._max_keys :
                    _k ,evicted =self ._idle .popitem (last =False )
                    drops .extend (c for c ,_ in evicted )
                bucket =[]
                self ._idle [key ]=bucket 
            else :
                self ._idle .move_to_end (key )
            if len (bucket )>=self ._max :
                drop_c ,_ =bucket .pop (0 )
                drops .append (drop_c )
            bucket .append ((conn ,time .monotonic ()+self ._ttl ))
        for drop in drops :
            try :
                drop .close ()
            except Exception :
                pass 
_bk_conn_pool =_BKConnPool ()
def _has_http_proxy ()->bool :
    for k in ('http_proxy','https_proxy','all_proxy'):
        if os .environ .get (k )or os .environ .get (k .upper ()):
            return True 
    return bool (urllib .request .getproxies ())
def _bk_build_headers (url :str ,headers :dict |None ,accept :str ,range_header :str |None =None )->dict :
    out ={
    'User-Agent':'qqlive',
    'Referer':'https://live.cctv.cn/',
    'Accept':accept ,
    'Connection':'keep-alive',
    }
    if headers and url .startswith ('https://')and _is_valid_bk_url (url ):
        for key ,value in headers .items ():
            for exist in list (out .keys ()):
                if exist .lower ()==key .lower ():
                    out .pop (exist ,None )
            out [key ]=value 
    if range_header :
        out ['Range']=header_value_clean (range_header )
    return out 
def _bk_read_exact_limit (resp ,limit :int ,deadline :float |None =None )->bytes :
    buf =bytearray ()
    while len (buf )<limit :
        if deadline is not None and time .monotonic ()>=deadline :
            raise TimeoutError ('timed out')
        chunk =resp .read (min (262144 ,limit -len (buf )))
        if not chunk :
            break 
        buf .extend (chunk )
    return bytes (buf )
def _bk_http_open (url :str ,headers :dict |None =None ,accept :str ='*/*',method :str ='GET',timeout :float =8.0 ,range_header :str |None =None ,max_bytes :int =35 *1024 *1024 ,probe_bytes :int |None =None ):
    if urllib .request .urlopen is not _ORIG_URLOPEN or _has_http_proxy ():
        req =bk_request (url ,headers ,accept ,method )
        if range_header :
            req .add_header ('Range',header_value_clean (range_header ))
        with urllib .request .urlopen (req ,timeout =timeout )as r :
            final_url =(r .geturl ()if hasattr (r ,'geturl')else '')or url 
            hdrs =getattr (r ,'headers',None )or {}
            status =getattr (r ,'status',200 )
            if method =='HEAD':
                r .read ()
                body =b''
            elif probe_bytes :
                body =_bk_read_exact_limit (r ,probe_bytes )
            else :
                body =r .read ()
            if method !='HEAD'and not probe_bytes and len (body )>max_bytes :
                raise http .client .HTTPException ('response too large')
            return status ,hdrs ,final_url ,body 
    current_url =url 
    orig_origin =urllib .parse .urlsplit (url )[:2 ]
    for _hop in range (4 ):
        parts =urllib .parse .urlsplit (current_url )
        scheme =parts .scheme .lower ()
        host =parts .hostname 
        if scheme not in ('http','https')or not host :
            raise ValueError (f'invalid url: {current_url }')
        port =parts .port or (443 if scheme =='https'else 80 )
        path =(parts .path or '/')+(('?'+parts .query )if parts .query else '')
        use_hdrs =dict (headers )if (headers and parts [:2 ]==orig_origin )else {k :v for k ,v in (headers or {}).items ()if k .lower ()!='uid'}
        req_headers =_bk_build_headers (current_url ,use_hdrs ,accept ,range_header )
        uid =next ((v for k ,v in req_headers .items ()if k .lower ()=='uid'),'')
        for sock_try in range (2 ):
            conn ,reused =_bk_conn_pool .acquire (scheme ,host ,port ,timeout ,uid )
            partial_buf =bytearray ()
            status =0 
            hdrs =None 
            cl_val =None 
            try :
                conn .request (method ,path ,headers =req_headers )
                resp =conn .getresponse ()
                status =resp .status 
                hdrs =resp .headers 
                cl_val =resp .getheader ('Content-Length')
                read_dl =time .monotonic ()+(max (2.5 ,float (timeout )*1.6 )if probe_bytes else max (14.0 ,float (timeout )*2.5 ))
                if method =='HEAD':
                    resp .read ()
                    body =b''
                elif probe_bytes :
                    body =_bk_read_exact_limit (resp ,probe_bytes ,deadline =read_dl )
                else :
                    while len (partial_buf )<=max_bytes :
                        if time .monotonic ()>=read_dl :
                            raise TimeoutError ('timed out')
                        chunk =resp .read (min (262144 ,max_bytes +1 -len (partial_buf )))
                        if not chunk :
                            break 
                        partial_buf .extend (chunk )
                    body =bytes (partial_buf )
                if method !='HEAD'and not probe_bytes and len (body )>max_bytes :
                    conn .close ()
                    raise http .client .HTTPException ('response too large')
                if method !='HEAD'and cl_val and cl_val .strip ().isdigit ():
                    total_int =int (cl_val .strip ())
                    exp_len =min (probe_bytes ,total_int )if probe_bytes else total_int 
                    if len (body )<exp_len :
                        conn .close ()
                        raise http .client .IncompleteRead (body ,exp_len -len (body ))
                full_probe =bool (probe_bytes and status ==206 and cl_val and cl_val .strip ().isdigit ()and len (body )==int (cl_val .strip ()))
                keep =200 <=status <300 and not resp .will_close and (not probe_bytes or full_probe )
                ctype =(hdrs .get ('Content-Type')or '').lower ()
                if ctype .startswith ('text/html')or (method !='HEAD'and not body ):
                    keep =False 
                if keep :
                    _bk_conn_pool .release (scheme ,host ,port ,conn ,uid )
                else :
                    conn .close ()
                break 
            except (http .client .RemoteDisconnected ,http .client .BadStatusLine ,http .client .ImproperConnectionState ,ConnectionResetError ,BrokenPipeError ):
                try :
                    conn .close ()
                except Exception :
                    pass 
                if sock_try ==0 and not partial_buf :
                    time .sleep (0.08 )
                    continue 
                raise 
            except (http .client .IncompleteRead ,TimeoutError ,socket .timeout )as exc :
                try :
                    conn .close ()
                except Exception :
                    pass 
                if reused and sock_try ==0 and not partial_buf and not (isinstance (exc ,http .client .IncompleteRead )and exc .partial ):
                    continue 
                raise 
            except Exception :
                try :
                    conn .close ()
                except Exception :
                    pass 
                raise 
        if status in (301 ,302 ,303 ,307 ,308 ):
            loc =hdrs .get ('Location')or hdrs .get ('location')
            if loc :
                next_url =urllib .parse .urljoin (current_url ,loc )
                if not _is_valid_bk_url (next_url ):
                    raise urllib .error .HTTPError (next_url ,403 ,'Forbidden redirect target',hdrs ,None )
                current_url =next_url 
                continue 
        if status >=400 :
            raise urllib .error .HTTPError (current_url ,status ,f'HTTP {status }',hdrs ,io .BytesIO (body ))
        return status ,hdrs ,current_url ,body 
    raise http .client .HTTPException ('too many redirects')
_ORIG_BK_HTTP_OPEN =_bk_http_open 
def _bk_fetch_ts_via_ranges (url :str ,headers :dict |None =None ,timeout :float =6.0 ,initial_buf :bytes =b'',total_len :int |None =None ,max_bytes :int =35 *1024 *1024 ,base_headers =None ):
    buf =bytearray (initial_buf )
    step_size =1048576 
    out_hdrs =dict (base_headers .items ())if base_headers and hasattr (base_headers ,'items')else {}
    for _step in range (24 ):
        if total_len is not None and len (buf )>=total_len :
            break 
        end_b =min (total_len -1 ,len (buf )+step_size -1 )if total_len is not None else (len (buf )+step_size -1 )
        r_spec =f'bytes={len (buf )}-{end_b }'
        try :
            st ,rh ,final_u ,chunk =_bk_http_open (url ,headers ,'*/*','GET',timeout =timeout ,range_header =r_spec ,max_bytes =max_bytes )
        except http .client .IncompleteRead as e :
            if not e .partial :
                raise 
            chunk =e .partial 
            st =206 
            rh ={}
            final_u =url 
        if st ==200 and len (buf )==0 :
            return st ,rh ,final_u ,chunk 
        if st !=206 or not chunk :
            raise http .client .IncompleteRead (bytes (buf ),(total_len -len (buf ))if total_len else step_size )
        if not out_hdrs and hasattr (rh ,'items'):
            out_hdrs =dict (rh .items ())
        if total_len is None and hasattr (rh ,'get'):
            cr =rh .get ('Content-Range')or rh .get ('content-range')or ''
            if '/'in cr :
                tot_s =cr .rsplit ('/',1 )[-1 ].strip ()
                if tot_s .isdigit ():
                    total_len =int (tot_s )
                    if total_len >max_bytes :
                        raise http .client .HTTPException ('response too large')
        buf .extend (chunk )
        if total_len is None and len (chunk )<step_size :
            total_len =len (buf )
            break 
    if total_len is not None and len (buf )<total_len :
        raise http .client .IncompleteRead (bytes (buf ),total_len -len (buf ))
    body =bytes (buf [:total_len ])if total_len is not None else bytes (buf )
    clean_hdrs ={k :v for k ,v in out_hdrs .items ()if k .lower ()not in ('content-range','content-length')}
    clean_hdrs .setdefault ('Content-Type','video/mp2t')
    clean_hdrs .setdefault ('Accept-Ranges','bytes')
    clean_hdrs ['Content-Length']=str (len (body ))
    return 200 ,clean_hdrs ,url ,body 
def fetch_abs_playlist (url ,depth =0 ,headers :dict |None =None ,timeout :float =8.0 ):
    _st ,_hdrs ,final ,raw =_bk_http_open (url ,headers ,'application/vnd.apple.mpegurl,application/json,*/*','GET',timeout )
    text =raw .decode ('utf-8','replace')
    if depth <2 and '#EXT-X-STREAM-INF'in text :
        variant =highest_muxed_variant (text )
        if not variant :
            lines =text .splitlines ()
            for i ,ln in enumerate (lines ):
                if ln .strip ().startswith ('#EXT-X-STREAM-INF'):
                    for j in range (i +1 ,len (lines )):
                        s =lines [j ].strip ()
                        if s and (not s .startswith ('#')):
                            variant =s 
                            break 
                    break 
        if variant :
            next_url =urllib .parse .urljoin (final ,variant )
            origin =urllib .parse .urlsplit (url )[:2 ]
            same_origin =origin ==urllib .parse .urlsplit (final )[:2 ]==urllib .parse .urlsplit (next_url )[:2 ]
            next_headers =dict (headers )if (headers and same_origin )else {}
            return fetch_abs_playlist (next_url ,depth +1 ,headers =next_headers ,timeout =timeout )
    return rewrite_playlist_urls (text ,final )

BK_CATCHUP_CACHE_MAX =64 
_bk_catchup_cache :collections .OrderedDict [tuple [str ,int ,int ],dict ]=collections .OrderedDict ()
_bk_catchup_lock =threading .Lock ()
_bk_catchup_inflight :dict [tuple [str ,int ,int ,str ],dict ]={}
_active_catchup_count =0
_active_catchup_lock =threading .Lock ()

BK_VOD_SESSION_MAX =64
BK_VOD_SESSION_TTL =3600.0
_bk_vod_sessions :collections .OrderedDict [str ,dict ]=collections .OrderedDict ()
_bk_vod_lock =threading .Lock ()
_BK_SEQ_SEG_RE =re .compile (r'^(.*/\d+-\d+-)(\d+)(\.ts(?:\?.*)?)$')

def _is_drm_encrypted_playlist (playlist :str )->bool :
    for line in str (playlist or '').splitlines ():
        s =line .strip ()
        if not s .startswith (('#EXT-X-KEY:','#EXT-X-SESSION-KEY:')):
            continue
        upper =s .upper ()
        if 'METHOD=SM4-CBC'in upper or 'METHOD=SAMPLE-AES'in upper or 'URN:UUID:3D5E6D35-9B9A-41E8-B843-DD3C6E72C42C'in upper :
            return True
    return False

def _parse_bk_playlist_entries (playlist :str )->list [dict ]:
    entries :list [dict ]=[]
    cur_pdt :float |None =None
    cur_pdt_raw :str |None =None
    cur_dur :float |None =None
    for line in playlist .splitlines ():
        s =line .strip ()
        if s .startswith ('#EXT-X-PROGRAM-DATE-TIME:'):
            cur_pdt_raw =s .split (':',1 )[1 ].strip ()
            cur_pdt =_parse_pdt_ts (cur_pdt_raw )
            continue
        if s .startswith ('#EXTINF:'):
            try :
                cur_dur =float (s [8 :].split (',',1 )[0 ].strip ())
            except ValueError :
                cur_dur =None
            continue
        if s and not s .startswith ('#'):
            entries .append ({'url':s ,'dur':cur_dur ,'pdt':cur_pdt ,'pdt_raw':cur_pdt_raw })
            cur_pdt =None
            cur_pdt_raw =None
            cur_dur =None
    return entries

_bk_host_penalty_until :dict [tuple [str ,str ],float ]={}
_bk_host_penalty_lock =threading .Lock ()

def _bk_mark_host_slow (url :str )->None :
    if bk_playurls is not _ORIG_BK_PLAYURLS or _bk_http_open is not _ORIG_BK_HTTP_OPEN :
        return 
    orig =urllib .parse .urlsplit (url )[:2 ]
    if len (orig )==2 and orig [0 ]=='https'and orig [1 ]:
        with _bk_host_penalty_lock :
            if len (_bk_host_penalty_until )>=64 :
                _bk_host_penalty_until .clear ()
            _bk_host_penalty_until [orig ]=time .monotonic ()+180.0 

def _bk_clear_host_slow (url :str )->None :
    orig =urllib .parse .urlsplit (url )[:2 ]
    if len (orig )==2 and orig [1 ]:
        with _bk_host_penalty_lock :
            _bk_host_penalty_until .pop (orig ,None )

def _bk_is_host_penalized (orig :tuple )->bool :
    if bk_playurls is not _ORIG_BK_PLAYURLS or _bk_http_open is not _ORIG_BK_HTTP_OPEN :
        return False 
    with _bk_host_penalty_lock :
        until =_bk_host_penalty_until .get (orig ,0.0 )
        if until and time .monotonic ()<until :
            return True 
        if until :
            _bk_host_penalty_until .pop (orig ,None )
        return False 

def _prefer_bk_playback_urls (urls :list [str ],preferred_origin :tuple |None =None )->list [str ]:
    def _rank (u :str )->int :
        orig =urllib .parse .urlsplit (u )[:2 ]
        if preferred_origin and len (preferred_origin )==2 and orig ==preferred_origin :
            return 0 
        if _bk_is_host_penalized (orig ):
            return 2 
        return 1 
    return sorted (urls ,key =_rank )

def _replace_url_origin (url :str ,scheme :str ,netloc :str )->str :
    p =urllib .parse .urlsplit (url )
    return urllib .parse .urlunsplit ((scheme ,netloc ,p .path ,p .query ,p .fragment ))

def _resolve_bk_point (ch ,playback_ts :int ,validate_first :bool =False ,deadline_sec :float =14.0 ,max_rounds :int =6 ,preferred_origin :tuple |None =None )->dict :
    last_err ='bk catchup unavailable'
    deadline =time .monotonic ()+deadline_sec
    api_fails =0
    for _round_idx in range (max (1 ,int (max_rounds ))):
        if _round_idx >0 and time .monotonic ()>=deadline :
            break
        try :
            urls ,hdrs =_unpack_bk_playurls (bk_playurls (ch .sid ,ch .pid ,ch .defn ,wait_limit =False ,playbacktime =playback_ts ))
            api_fails =0
        except Exception as e :
            if _is_bk_copyright_error (str (e )):
                raise
            last_err =f'{type (e ).__name__ }: {e }'
            api_fails +=1
            if api_fails >=4 :
                break
            if bk_playurls is _ORIG_BK_PLAYURLS :
                time .sleep (0.35 *api_fails )
            continue
        ordered_urls =_prefer_bk_playback_urls (urls ,preferred_origin )[:4 ]
        pl_timeout =3.0 if len (ordered_urls )>1 else 5.0
        for cand in ordered_urls :
            if time .monotonic ()>=deadline :
                break
            alt_hosts =_bk_alt_hosts (urls ,cand )
            try :
                pl =fetch_abs_playlist (cand ,headers =hdrs ,timeout =pl_timeout )
                if not pl .lstrip ().startswith ('#EXTM3U')or '#EXTINF:'not in pl :
                    last_err ='invalid bk catchup playlist'
                    continue
                if _is_drm_encrypted_playlist (pl ):
                    raise RuntimeError ('ChinaDRM (SM4-CBC) 加密流暂不支持第三方解密')
                entries =_parse_bk_playlist_entries (pl )
                if not entries :
                    last_err ='empty bk catchup playlist'
                    continue
                chosen_url =cand
                if validate_first :
                    first_seg =entries [0 ]['url']
                    if first_seg and _is_valid_bk_url (first_seg ):
                        ok_seg ,seg_err =_bk_validate_first_segment (first_seg ,cand ,hdrs ,alt_hosts =alt_hosts ,lightweight =True )
                        if not ok_seg :
                            last_err =seg_err or 'bk catchup first segment invalid'
                            continue
                        if isinstance (seg_err ,tuple )and len (seg_err )==2 :
                            cand_parts =urllib .parse .urlsplit (cand )[:2 ]
                            if seg_err !=cand_parts :
                                chosen_url =_replace_url_origin (cand ,seg_err [0 ],seg_err [1 ])
                                alt_hosts =_bk_alt_hosts (urls ,chosen_url )
                                old_origin =f'{cand_parts [0 ]}://{cand_parts [1 ]}'
                                new_origin =f'{seg_err [0 ]}://{seg_err [1 ]}'
                                pl =pl .replace (old_origin ,new_origin )
                                for entry in entries :
                                    if urllib .parse .urlsplit (entry ['url'])[:2 ]==cand_parts :
                                        entry ['url']=_replace_url_origin (entry ['url'],seg_err [0 ],seg_err [1 ])
                cp =urllib .parse .urlsplit (chosen_url )
                all_alt_hosts =tuple (dict .fromkeys (([(cp .scheme ,cp .netloc )]if cp .scheme =='https'and cp .netloc else [])+list (alt_hosts )))
                return {
                'm3u8_url':chosen_url ,
                'alt_hosts':all_alt_hosts ,
                'headers':dict (hdrs ),
                'entries':entries ,
                'playlist':pl ,
                'mono_ts':time .monotonic (),
                }
            except urllib .error .HTTPError as e :
                last_err =f'HTTPError: {e }'
            except (http .client .HTTPException ,OSError )as e :
                _bk_mark_host_slow (cand )
                last_err =f'{type (e ).__name__ }: {e }'
            except Exception as e :
                if _is_bk_copyright_error (str (e )):
                    raise
                last_err =f'{type (e ).__name__ }: {e }'
    raise RuntimeError (last_err )
_ORIG_RESOLVE_BK_POINT =_resolve_bk_point

def _render_bk_vod_playlist (session :dict ,origin :str ,now_wall :float )->str :
    origin_pfx =origin .rstrip ('/')if origin else ''
    slug =session ['slug']
    sid =session ['sid']
    if session ['mode']=='seq':
        with session ['lock']:
            start_seq =int (session ['start_seq'])
            avg_dur =float (session ['avg_dur'])
            init_durs =session .get ('init_durs',{})
            start_pdt =float (session ['start_pdt'])
            start_pdt_raw =session .get ('start_pdt_raw')
            is_event =bool (session .get ('is_event'))
            if is_event :
                est_end =start_seq +max (1 ,int ((now_wall -15.0 -start_pdt )/avg_dur ))
                end_seq =min (start_seq +3999 ,max (int (session ['end_seq']),est_end ))
                session ['end_seq']=end_seq
            else :
                end_seq =min (start_seq +3999 ,int (session ['end_seq']))
        ptype ='EVENT'if is_event else 'VOD'
        lines =[
        '#EXTM3U',
        '#EXT-X-VERSION:3',
        f'#EXT-X-PLAYLIST-TYPE:{ptype }',
        '#EXT-X-TARGETDURATION:12',
        '#EXT-X-START:TIME-OFFSET=0',
        f'#EXT-X-MEDIA-SEQUENCE:{start_seq }',
        ]
        if start_pdt_raw :
            lines .append (f'#EXT-X-PROGRAM-DATE-TIME:{start_pdt_raw }')
        for seq in range (start_seq ,end_seq +1 ):
            dur =float (init_durs .get (seq ,avg_dur ))
            lines .append (f'#EXTINF:{dur :.3f},')
            lines .append (f'{origin_pfx }/bk-vod/{slug }/{sid }/{seq }.ts')
        if not is_event :
            lines .append ('#EXT-X-ENDLIST')
        return '\n'.join (lines )+'\n'
    total_slots =int (session ['total_slots'])
    slot_dur =float (session ['slot_dur'])
    slot_durs =session .get ('slot_durs',{})
    lines =[
    '#EXTM3U',
    '#EXT-X-VERSION:3',
    '#EXT-X-PLAYLIST-TYPE:VOD',
    '#EXT-X-TARGETDURATION:12',
    '#EXT-X-START:TIME-OFFSET=0',
    '#EXT-X-MEDIA-SEQUENCE:0',
    ]
    if session .get ('base_pdt_raw'):
        lines .append (f"#EXT-X-PROGRAM-DATE-TIME:{session ['base_pdt_raw']}")
    for idx in range (total_slots ):
        dur =float (slot_durs .get (idx ,slot_dur ))
        lines .append (f'#EXTINF:{dur :.3f},')
        lines .append (f'{origin_pfx }/bk-vod/{slug }/{sid }/{idx }.ts')
    lines .append ('#EXT-X-ENDLIST')
    return '\n'.join (lines )+'\n'

def _store_bk_vod_session (sid :str ,sess :dict )->None :
    with _bk_vod_lock :
        _bk_vod_sessions [sid ]=sess
        _bk_vod_sessions .move_to_end (sid )
        while len (_bk_vod_sessions )>BK_VOD_SESSION_MAX :
            _bk_vod_sessions .popitem (last =False )

def _is_bk_copyright_error (msg :str )->bool :
    text =str (msg or '')
    lower =text .lower ()
    return ('iretcode=12'in text )or ('iretcode=55'in text )or ('iretcode=57'in text )or ('版权'in text )or ('chinadrm'in lower )or ('sm4-cbc'in lower )

def _parse_pdt_ts (val :str )->float |None :
    s =val .strip ()
    if s .upper ().endswith ('Z'):
        s =s [:-1 ]+'+00:00'
    try :
        dt =datetime .datetime .fromisoformat (s )
        if dt .tzinfo is None :
            dt =dt .replace (tzinfo =datetime .timezone (datetime .timedelta (hours =8 )))
        return dt .timestamp ()
    except Exception :
        return None

def _apply_catchup_endlist (playlist :str ,start_ts :int ,end_ts :int ,now :float )->str :
    if end_ts >=now -60 :
        return playlist
    lines =playlist .splitlines ()
    header :list [str ]=[]
    segments :list [tuple [float |None ,list [str ]]]=[]
    cur_tags :list [str ]=[]
    cur_pdt :float |None =None
    in_segments =False
    has_endlist =False
    for line in lines :
        stripped =line .strip ()
        if stripped =='#EXT-X-ENDLIST':
            has_endlist =True
            continue
        if stripped .startswith ('#EXT-X-PROGRAM-DATE-TIME:'):
            in_segments =True
            cur_pdt =_parse_pdt_ts (stripped .split (':',1 )[1 ])
            cur_tags .append (line )
            continue
        if stripped .startswith (('#EXTINF:','#EXT-X-DISCONTINUITY','#EXT-X-KEY:','#EXT-X-MAP:','#EXT-X-BYTERANGE:')):
            in_segments =True
            cur_tags .append (line )
            continue
        if stripped and not stripped .startswith ('#'):
            in_segments =True
            cur_tags .append (line )
            segments .append ((cur_pdt ,cur_tags ))
            cur_tags =[]
            cur_pdt =None
            continue
        if not in_segments :
            header .append (line )
        else :
            cur_tags .append (line )
    if not segments or not any (pdt is not None for pdt ,_ in segments ):
        return playlist
    kept :list [str ]=[]
    kept_count =0
    max_kept_pdt :float |None =None
    reached_end =False
    for pdt ,seg_lines in segments :
        if pdt is not None and pdt >end_ts :
            reached_end =True
            break
        kept .extend (seg_lines )
        kept_count +=1
        if pdt is not None :
            max_kept_pdt =pdt
    if kept_count ==0 :
        return playlist
    if max_kept_pdt is not None and max_kept_pdt >=end_ts -10 :
        reached_end =True
    if not reached_end and not has_endlist :
        return playlist
    out =header +kept
    if reached_end or has_endlist :
        out .append ('#EXT-X-ENDLIST')
    return '\n'.join (out )+('\n'if playlist .endswith ('\n')else '')

def _prefix_bk_origin (playlist :str ,origin :str )->str :
    if not origin :
        return playlist
    origin =origin .rstrip ('/')
    out =re .sub (r'(?m)^(/bk/[^\r\n]+)$',lambda m :origin +m .group (1 ),playlist )
    return re .sub (r'(URI=")(/bk/[^"]+)(")',lambda m :m .group (1 )+origin +m .group (2 )+m .group (3 ),out )

def _fetch_bk_catchup_playlist_impl (ch ,start_ts :int ,end_ts :int ,origin :str ='')->str :
    now_wall =time .time ()
    is_completed =end_ts <now_wall -60
    is_long_ongoing =(not is_completed )and (now_wall -start_ts >=30 )
    use_vod =(is_completed and (end_ts -start_ts >=30 ))or is_long_ongoing
    sid =''
    if use_vod :
        sid =hashlib .sha256 (f'{ch .slug }:{int (start_ts )}:{int (end_ts )if is_completed else 0 }'.encode ('utf-8')).hexdigest ()[:16 ]
        now_mono =time .monotonic ()
        with _bk_vod_lock :
            existing =_bk_vod_sessions .get (sid )
            if existing :
                if (now_mono -existing .get ('last_access',0 ))<BK_VOD_SESSION_TTL :
                    existing ['last_access']=now_mono
                    _bk_vod_sessions .move_to_end (sid )
                else :
                    _bk_vod_sessions .pop (sid ,None )
                    existing =None
        if existing :
            return _render_bk_vod_playlist (existing ,origin ,now_wall )

    cache_key =(ch .slug ,int (start_ts ),int (end_ts ))
    first_req_ts :float |None =None
    cached_entry =None
    now_mono =time .monotonic ()
    with _bk_catchup_lock :
        item =_bk_catchup_cache .get (cache_key )
        if item :
            first_req_ts =item .get ('first_req_ts')
            if now_mono <item .get ('expires_at',0 )and (now_mono -item .get ('url_ts',0 ))<=240.0 :
                _bk_catchup_cache .move_to_end (cache_key )
                cached_entry =dict (item )
            else :
                _bk_catchup_cache .pop (cache_key ,None )
    if cached_entry :
        c_urls =[cached_entry ['m3u8_url']]
        for alt_s ,alt_n in (cached_entry .get ('alt_hosts')or ()):
            cu_alt =_replace_url_origin (cached_entry ['m3u8_url'],alt_s ,alt_n )
            if cu_alt not in c_urls :
                c_urls .append (cu_alt )
        for cu in c_urls :
            try :
                pl =fetch_abs_playlist (cu ,headers =cached_entry ['headers'],timeout =2.5 )
                if pl .lstrip ().startswith ('#EXTM3U')and '#EXTINF:'in pl :
                    if _is_drm_encrypted_playlist (pl ):
                        raise RuntimeError ('ChinaDRM (SM4-CBC) 加密流暂不支持第三方解密')
                    pl =_apply_catchup_endlist (pl ,start_ts ,end_ts ,time .time ())
                    with ch .lock :
                        proxied =bk_segment_playlist (ch ,cu ,pl ,time .monotonic (),alt_hosts =cached_entry ['alt_hosts'],headers_override =cached_entry ['headers'])
                    return _prefix_bk_origin (proxied ,origin )
            except Exception as e :
                if _is_bk_copyright_error (str (e )):
                    raise
                continue
        with _bk_catchup_lock :
            _bk_catchup_cache .pop (cache_key ,None )
    now_mono =time .monotonic ()
    if first_req_ts is None :
        first_req_ts =now_mono
    elapsed =max (0 ,int (now_mono -first_req_ts ))
    now_wall =int (time .time ())
    playback_ts =min (int (start_ts )+elapsed ,max (int (start_ts ),now_wall -10 ))if elapsed >0 else int (start_ts )
    fut_b =None 
    if use_vod and is_completed and elapsed ==0 and _resolve_bk_point is _ORIG_RESOLVE_BK_POINT and bk_playurls is _ORIG_BK_PLAYURLS :
        end_probe_early =max (int (start_ts )+10 ,int (end_ts )-15 )
        b_box =[None ]
        def _run_end_probe ():
            time .sleep (0.15 )
            try :
                b_box [0 ]=_resolve_bk_point (ch ,end_probe_early ,validate_first =False ,deadline_sec =4.0 ,max_rounds =1 )
            except Exception :
                b_box [0 ]=None 
        t_b =threading .Thread (target =_run_end_probe ,daemon =True )
        t_b .start ()
        fut_b =(t_b ,b_box )
    res_a =_resolve_bk_point (ch ,playback_ts ,validate_first =True )
    pref_a =urllib .parse .urlsplit (res_a ['m3u8_url'])[:2 ]
    init_pref =pref_a if (pref_a [0 ]=='https'and pref_a [1 ])else None
    if use_vod and elapsed ==0 :
        entries_a =res_a ['entries']
        first_a =entries_a [0 ]
        m_a =_BK_SEQ_SEG_RE .match (first_a ['url'])
        can_slot =(not m_a )and is_completed and len (entries_a )>=2 and (end_ts -start_ts )>=60
        if m_a or can_slot :
            end_probe_ts =max (int (start_ts )+10 ,int (end_ts )-15 )if is_completed else max (int (start_ts )+10 ,int (now_wall )-15 )
            if fut_b is not None :
                fut_b [0 ].join (timeout =2.5 )
                res_b =fut_b [1 ][0 ]
            elif is_completed or _resolve_bk_point is not _ORIG_RESOLVE_BK_POINT or bk_playurls is not _ORIG_BK_PLAYURLS :
                try :
                    res_b =_resolve_bk_point (ch ,end_probe_ts ,validate_first =False ,deadline_sec =3.0 )
                except Exception :
                    res_b =None
            else :
                res_b =None
            if m_a :
                start_seq =int (m_a .group (2 ))
                prefix ,suffix =m_a .group (1 ),m_a .group (3 )
                durs_a =[float (e ['dur'])for e in entries_a if e .get ('dur')and float (e ['dur'])>0 ]
                raw_avg_a =(sum (durs_a )/len (durs_a ))if durs_a else 5.5
                pdt_a =float (first_a ['pdt'])if first_a .get ('pdt')is not None else float (start_ts )
                pdt_a_raw =first_a .get ('pdt_raw')
                init_durs :dict [int ,float ]={}
                for e in entries_a :
                    em =_BK_SEQ_SEG_RE .match (e ['url'])
                    if em and e .get ('dur')and float (e ['dur'])>0 :
                        init_durs [int (em .group (2 ))]=float (e ['dur'])
                avg_dur =max (1.5 ,min (10.0 ,raw_avg_a ))
                est_end_seq :int |None =None
                if res_b and res_b .get ('entries'):
                    last_b =res_b ['entries'][-1 ]
                    m_b =_BK_SEQ_SEG_RE .match (last_b ['url'])
                    if m_b :
                        seq_b =int (m_b .group (2 ))
                        pdt_b =float (last_b ['pdt'])if last_b .get ('pdt')is not None else float (end_probe_ts )
                        if seq_b >start_seq and pdt_b >pdt_a +1.0 :
                            avg_dur =max (1.5 ,min (10.0 ,(pdt_b -pdt_a )/(seq_b -start_seq )))
                            if is_completed :
                                est_end_seq =int (round (seq_b +(float (end_ts )-pdt_b )/avg_dur ))
                            else :
                                est_end_seq =max (seq_b ,start_seq +max (1 ,int ((now_wall -15.0 -pdt_a )/avg_dur )))
                if est_end_seq is None :
                    target_end =float (end_ts )if is_completed else (now_wall -15.0 )
                    est_end_seq =start_seq +max (1 ,int (round ((target_end -pdt_a )/avg_dur )))
                end_seq =min (start_seq +3999 ,max (start_seq ,est_end_seq ))
                if end_seq >start_seq :
                    sess ={
                    'mode':'seq',
                    'sid':sid ,
                    'slug':ch .slug ,
                    'start_ts':int (start_ts ),
                    'end_ts':int (end_ts ),
                    'prefix':prefix ,
                    'suffix':suffix ,
                    'headers':dict (res_a ['headers']),
                    'alt_hosts':res_a ['alt_hosts'],
                    'preferred_origin':init_pref ,
                    'token_ts':res_a ['mono_ts'],
                    'start_seq':start_seq ,
                    'end_seq':end_seq ,
                    'start_pdt':pdt_a ,
                    'start_pdt_raw':pdt_a_raw ,
                    'avg_dur':avg_dur ,
                    'init_durs':init_durs ,
                    'seg_overrides':{},
                    'is_event':not is_completed ,
                    'lock':threading .Lock (),
                    'last_access':time .monotonic (),
                    }
                    _store_bk_vod_session (sid ,sess )
                    return _render_bk_vod_playlist (sess ,origin ,now_wall )
            elif can_slot :
                durs_a =sorted (float (e ['dur'])for e in entries_a if e .get ('dur')and float (e ['dur'])>0 )
                raw_med =durs_a [len (durs_a )//2 ]if durs_a else 4.0
                slot_dur =max (2.0 ,min (10.0 ,raw_med ))
                total_slots =min (4000 ,max (1 ,int (round ((end_ts -start_ts )/slot_dur ))))
                base_pdt =float (first_a ['pdt'])if first_a .get ('pdt')is not None else float (start_ts )
                base_pdt_raw =first_a .get ('pdt_raw')
                slot_urls :dict [int ,tuple [str ,dict ,tuple ,float ]]={}
                slot_durs :dict [int ,float ]={}
                for idx_r ,point in enumerate ([res_a ,res_b ]):
                    if not point :
                        continue
                    for e_idx ,e in enumerate (point ['entries']):
                        epdt =e .get ('pdt')
                        slot_idx =int (round ((epdt -base_pdt )/slot_dur ))if epdt is not None else (e_idx if idx_r ==0 else -1 )
                        if 0 <=slot_idx <total_slots :
                            slot_urls [slot_idx ]=(e ['url'],dict (point ['headers']),point ['alt_hosts'],point ['mono_ts'])
                            if e .get ('dur')and float (e ['dur'])>0 :
                                slot_durs [slot_idx ]=float (e ['dur'])
                sess ={
                'mode':'slot',
                'sid':sid ,
                'slug':ch .slug ,
                'start_ts':int (start_ts ),
                'end_ts':int (end_ts ),
                'slot_dur':slot_dur ,
                'total_slots':total_slots ,
                'base_pdt':base_pdt ,
                'base_pdt_raw':base_pdt_raw ,
                'slot_urls':slot_urls ,
                'slot_durs':slot_durs ,
                'preferred_origin':init_pref ,
                'lock':threading .Lock (),
                'last_access':time .monotonic (),
                }
                _store_bk_vod_session (sid ,sess )
                return _render_bk_vod_playlist (sess ,origin ,now_wall )

    save_mono =res_a ['mono_ts']
    entry ={
    'm3u8_url':res_a ['m3u8_url'],
    'alt_hosts':res_a ['alt_hosts'],
    'headers':dict (res_a ['headers']),
    'first_req_ts':first_req_ts ,
    'url_ts':save_mono ,
    'expires_at':save_mono +BK_URL_TTL ,
    }
    with _bk_catchup_lock :
        _bk_catchup_cache [cache_key ]=entry
        _bk_catchup_cache .move_to_end (cache_key )
        while len (_bk_catchup_cache )>BK_CATCHUP_CACHE_MAX :
            _bk_catchup_cache .popitem (last =False )
    pl =_apply_catchup_endlist (res_a ['playlist'],start_ts ,end_ts ,time .time ())
    with ch .lock :
        proxied =bk_segment_playlist (ch ,res_a ['m3u8_url'],pl ,save_mono ,alt_hosts =res_a ['alt_hosts'],headers_override =res_a ['headers'])
    return _prefix_bk_origin (proxied ,origin )

def fetch_bk_catchup_playlist (ch ,start_ts :int ,end_ts :int ,origin :str ='')->str :
    global _active_catchup_count
    inflight_key =(ch .slug ,int (start_ts ),int (end_ts ),origin )
    with _bk_catchup_lock :
        existing_slot =_bk_catchup_inflight .get (inflight_key )
        if existing_slot is not None :
            leader =False
            slot =existing_slot
        else :
            leader =True
            slot ={'event':threading .Event (),'result':None ,'error':None }
            _bk_catchup_inflight [inflight_key ]=slot
    if not leader :
        slot ['event'].wait (timeout =18.0 )
        if slot ['error']is not None :
            raise slot ['error']
        if slot ['result']is not None :
            return slot ['result']
    with _active_catchup_lock :
        _active_catchup_count +=1
    try :
        res =_fetch_bk_catchup_playlist_impl (ch ,start_ts ,end_ts ,origin =origin )
        slot ['result']=res
        return res
    except Exception as exc :
        slot ['error']=exc
        raise
    finally :
        with _active_catchup_lock :
            _active_catchup_count =max (0 ,_active_catchup_count -1 )
        with _bk_catchup_lock :
            if _bk_catchup_inflight .get (inflight_key )is slot :
                _bk_catchup_inflight .pop (inflight_key ,None )
        slot ['event'].set ()
DEFAULT_CHANNELS =[
('cctv1','CCTV-1 综合','2024078201','600001859','fhd'),
('cctv2','CCTV-2 财经','2024075401','600001800','fhd'),
('cctv3','CCTV-3 综艺','2024068501','600001801','fhd'),
('cctv4','CCTV-4 中文国际','2029797101','600001814','fhd'),
('cctv5','CCTV-5 体育','2024078401','600001818','fhd'),
('cctv5p','CCTV-5+ 体育赛事','2024078001','600001817','fhd'),
('cctv6','CCTV-6 电影','2013693901','600108442','fhd'),
('cctv7','CCTV-7 国防军事','2024072001','600004092','fhd'),
('cctv8','CCTV-8 电视剧','2029793001','600001803','fhd'),
('cctv9','CCTV-9 纪录','2024078601','600004078','fhd'),
('cctv10','CCTV-10 科教','2024078701','600001805','fhd'),
('cctv11','CCTV-11 戏曲','2027248701','600001806','fhd'),
('cctv12','CCTV-12 社会与法','2027248801','600001807','fhd'),
('cctv13','CCTV-13 新闻','2029797201','600001811','fhd'),
('cctv14','CCTV-14 少儿','2027248901','600001809','fhd'),
('cctv15','CCTV-15 音乐','2027249001','600001815','fhd'),
('cctv16','CCTV-16 奥林匹克','2027249101','600098637','fhd'),
('cctv164k','CCTV-16 4K','2027249301','600099502','fhd'),
('cctv17','CCTV-17 农业农村','2027249401','600001810','fhd'),
('cctv4k','CCTV-4K 超高清','2029810301','600002264','fhd'),
('cctv8k','CCTV-8K 超高清','2026774101','600156816','fhd'),
('cgtn','CGTN','2024181701','600014550','fhd'),
('cgtnfr','CGTN 法语','2024181801','600084704','fhd'),
('cgtnru','CGTN 俄语','2024181901','600084758','fhd'),
('cgtnar','CGTN 阿拉伯语','2024182001','600084782','fhd'),
('cgtnes','CGTN 西班牙语','2024182101','600084744','fhd'),
('cgtndoc','CGTN 纪录','2024182301','600084781','fhd'),
('cctvfyjc','CCTV 风云剧场','2025637102','600099658','shd'),
('cctvdyjc','CCTV 第一剧场','2026874202','600099655','shd'),
('cctvhjjc','CCTV 怀旧剧场','2026874302','600099620','shd'),
('bjws','北京卫视','2024052703','600002309','fhd'),
('jsws','江苏卫视','2024171103','600002521','fhd'),
('dfws','东方卫视','2024054503','600002483','fhd'),
('zjws','浙江卫视','2024054703','600002520','fhd'),
('hnws','湖南卫视','2024054803','600002475','fhd'),
('hbws','湖北卫视','2024171203','600002508','fhd'),
('gdws','广东卫视','2024060903','600002485','fhd'),
('gxws','广西卫视','2024060703','600002509','fhd'),
('hljws','黑龙江卫视','2029797003','600002498','fhd'),
('hainanws','海南卫视','2024055603','600002506','fhd'),
('cqws','重庆卫视','2024061103','600002531','fhd'),
('szws','深圳卫视','2024061303','600002481','fhd'),
('scws','四川卫视','2024061403','600002516','fhd'),
('henanws','河南卫视','2029797303','600002525','fhd'),
('dnws','东南卫视','2024061503','600002484','fhd'),
('gzws','贵州卫视','2024061603','600002490','fhd'),
('jxws','江西卫视','2024061703','600002503','fhd'),
('lnws','辽宁卫视','2024171303','600002505','fhd'),
('ahws','安徽卫视','2024171403','600002532','fhd'),
('hebws','河北卫视','2024171503','600002493','fhd'),
('sdws','山东卫视','2029787903','600002513','fhd'),
('tjws','天津卫视','2019927003','600152137','fhd'),
('jlws','吉林卫视','2025561503','600190405','fhd'),
('saxws','陕西卫视','2029795103','600190400','fhd'),
('nxws','宁夏卫视','2025608503','600190737','fhd'),
('nmgws','内蒙古卫视','2025561203','600190401','fhd'),
('ynws','云南卫视','2025561303','600190402','fhd'),
('shanxiws','山西卫视','2025560803','600190407','fhd'),
('gsws','甘肃卫视','2025561703','600190408','fhd'),
('qhws','青海卫视','2025559103','600190406','fhd'),
('xizangws','西藏卫视','2025558003','600190403','fhd'),
('xjws','新疆卫视','2050898603','600152138','fhd'),
('cetv1','CETV-1','2022823801','600171827','fhd'),
('guoxue','国学频道','2029360403','600213139','fhd')
]
ALIAS_MAP ={
'anhuiws':'ahws','beijingws':'bjws','cctv16hd':'cctv16','cctv5plus':'cctv5p',
'cctvdiyijuchang':'cctvdyjc','cctvfengyunjuchang':'cctvfyjc','cctvhuaijiujuchang':'cctvhjjc',
'cgtnalaboyu':'cgtnar','cgtneyu':'cgtnru','cgtnfayu':'cgtnfr','cgtnwaiyujilu':'cgtndoc',
'cgtnxibanyayu':'cgtnes','chongqingws':'cqws','dongfangws':'dfws','fujiandongnanws':'dnws',
'guangdongws':'gdws','guangxiws':'gxws','guizhouws':'gzws','hebeiws':'hebws',
'heilongjiangws':'hljws','hubeiws':'hbws','hunanws':'hnws','jiangsuws':'jsws',
'jiangxiws':'jxws','jilinws':'jlws','liaoningws':'lnws','neimengguws':'nmgws',
'ningxiaws':'nxws','qinghaiws':'qhws','shandongws':'sdws','shannxiws':'saxws',
'shenzhenws':'szws','sichuanws':'scws','tianjinws':'tjws','xinjiangws':'xjws',
'yunnanws':'ynws','zhejiangws':'zjws'
}
TVG_IDS ={
'cctv1':'CCTV1','cctv2':'CCTV2','cctv3':'CCTV3','cctv4':'CCTV4',
'cctv5':'CCTV5','cctv5p':'CCTV5+','cctv6':'CCTV6','cctv7':'CCTV7',
'cctv8':'CCTV8','cctv9':'CCTV9','cctv10':'CCTV10','cctv11':'CCTV11',
'cctv12':'CCTV12','cctv13':'CCTV13','cctv14':'CCTV14','cctv15':'CCTV15',
'cctv16':'CCTV16','cctv164k':'CCTV16','cctv17':'CCTV17','cctv4k':'CCTV4K',
'cctv8k':'CCTV-8K','cgtn':'CGTN英语','cgtnfr':'CGTN法语','cgtnru':'CGTN俄语',
'cgtnar':'CGTN阿语','cgtnes':'CGTN西语','cgtndoc':'CGTN纪录',
'cctvdyjc':'CCTV第一剧场','cctvfyjc':'CCTV风云剧场','cctvhjjc':'CCTV怀旧剧场',
'cetv1':'CETV1','bjws':'北京卫视','jsws':'江苏卫视','dfws':'东方卫视',
'zjws':'浙江卫视','hnws':'湖南卫视','hbws':'湖北卫视','gdws':'广东卫视',
'gxws':'广西卫视','hljws':'黑龙江卫视','hainanws':'海南卫视','cqws':'重庆卫视',
'szws':'深圳卫视','scws':'四川卫视','henanws':'河南卫视','dnws':'东南卫视',
'gzws':'贵州卫视','jxws':'江西卫视','lnws':'辽宁卫视','ahws':'安徽卫视',
'hebws':'河北卫视','sdws':'山东卫视','tjws':'天津卫视','jlws':'吉林卫视',
'saxws':'陕西卫视','nxws':'宁夏卫视','nmgws':'内蒙古卫视','ynws':'云南卫视',
'shanxiws':'山西卫视','qhws':'青海卫视','xizangws':'西藏卫视','xjws':'新疆卫视',
'gsws':'甘肃卫视','guoxue':'国学'
}
LOGO_BASE ='https://garysclub.sharewithyou.dpdns.org/logos/ysp-live-logos'
UA ='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
REFRESH_INTERVAL =10 
BK_REFRESH_INTERVAL =4 
IDLE_TIMEOUT =120 
BK_LOOP_IDLE_SEC =18 
LINK_IDLE_TIMEOUT =15.0 
WINDOW =300 
MAX_SEGS =120 
BK_URL_TTL =300 
BK_LIVE_URL_TTL =45 
BACKEND_CHANNELS ={
'cctv1','cctv2','cctv3','cctv4','cctv5','cctv5p','cctv7','cctv8',
'cctv9','cctv10','cctv11','cctv12','cctv13','cctv14','cctv15',
'cctv16','cctv17','cctv4k','cctv8k','cctv164k','cgtn','cgtnfr',
'cgtnru','cgtnar','cgtnes','cgtndoc'
}
TRUE_4K_CHANNELS ={'cctv4k','cctv8k','cctv164k'}
active_backend_channels =set (BACKEND_CHANNELS )
TIMESHIFT_SUPPORTED ={
"cctv1","cctv2","cctv3","cctv4","cctv5","cctv5p","cctv6","cctv7","cctv8","cctv9","cctv10",
"cctv11","cctv12","cctv13","cctv14","cctv15","cctv16","cctv164k","cctv17","cctv4k","cctv8k",
"cctvfyjc","cctvdyjc","cctvhjjc",
"cgtn","cgtnfr","cgtnru","cgtnar","cgtnes","cgtndoc","cetv1","guoxue",
"bjws","jsws","dfws","zjws","hnws","hbws","gdws","gxws",
"hljws","hainanws","cqws","szws","scws","henanws","dnws",
"gzws","jxws","lnws","ahws","hebws","sdws","tjws","jlws",
"saxws","nxws","nmgws","ynws","shanxiws","qhws","xizangws","xjws","gsws"
}
def get_channel_group (slug :str )->str :
    s =ALIAS_MAP .get (slug .lower (),slug .lower ())
    if s .startswith ("cctv")or s .startswith ("cgtn"):
        return "央视"
    return "卫视"
def parse_catchup_time_val (val_str :str |None )->int |None :
    if not val_str :
        return None 
    val =val_str .strip ()
    if not val :
        return None 
    cst =datetime .timezone (datetime .timedelta (hours =8 ))
    if 'T'in val or ('-'in val and ':'in val ):
        try :
            norm_val =re .sub (r'(\d{2}:\d{2}(?::\d{2})?) (\d{2}:?\d{2})$',r'\1+\2',val )
            iso_val =norm_val [:-1 ]+'+00:00'if norm_val .upper ().endswith ('Z')else norm_val 
            dt =datetime .datetime .fromisoformat (iso_val )
            if dt .tzinfo is None :
                dt =dt .replace (tzinfo =cst )
            return int (dt .timestamp ())
        except Exception :
            pass 
    is_utc =val .upper ().endswith ('Z')
    clean_val =re .sub (r'\.\d+','',val )
    digits ="".join (c for c in clean_val if c .isdigit ())
    if not digits :
        return None 
    if len (digits )==10 :
        return int (digits )
    if len (digits )==13 :
        return int (int (digits )/1000 )
    tz =datetime .timezone .utc if is_utc else cst 
    if len (digits )>=14 :
        try :
            dt =datetime .datetime .strptime (digits [:14 ],"%Y%m%d%H%M%S").replace (tzinfo =tz )
            return int (dt .timestamp ())
        except Exception :
            pass 
    if len (digits )==12 :
        try :
            dt =datetime .datetime .strptime (digits ,"%Y%m%d%H%M").replace (tzinfo =tz )
            return int (dt .timestamp ())
        except Exception :
            pass 
    return None 
def parse_catchup_query (query_str :str )->tuple [int ,int ]|None :
    if not query_str :
        return None 
    qs =urllib .parse .parse_qs (query_str )
    now =int (time .time ())
    start_ts =None 
    end_ts =None 
    if "playseek"in qs :
        ps =re .sub (r'(\d{2}:\d{2}(?::\d{2})?) (\d{2}:?\d{2})',r'\1+\2',qs ["playseek"][0 ].strip ())
        iso_pair =re .match (r'^(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)-(.*)$',ps )
        if iso_pair :
            start_ts =parse_catchup_time_val (iso_pair .group (1 ))
            end_ts =parse_catchup_time_val (iso_pair .group (2 ))if iso_pair .group (2 )else None 
        elif "-"in ps :
            parts =ps .split ("-",1 )
            start_ts =parse_catchup_time_val (parts [0 ])
            end_ts =parse_catchup_time_val (parts [1 ])if parts [1 ].strip ()else None 
        else :
            start_ts =parse_catchup_time_val (ps )
    if not start_ts and "start"in qs :
        start_ts =parse_catchup_time_val (qs ["start"][0 ])
    if not end_ts and "end"in qs :
        end_ts =parse_catchup_time_val (qs ["end"][0 ])
    if not start_ts and "utc"in qs :
        start_ts =parse_catchup_time_val (qs ["utc"][0 ])
    if not end_ts and "lutc"in qs :
        end_ts =parse_catchup_time_val (qs ["lutc"][0 ])
    if not start_ts and "starttime"in qs :
        start_ts =parse_catchup_time_val (qs ["starttime"][0 ])
    if not end_ts and "endtime"in qs :
        end_ts =parse_catchup_time_val (qs ["endtime"][0 ])
    if start_ts is not None :
        if start_ts <0 or start_ts >now +60 :
            return None 
        if end_ts is None or end_ts <=start_ts :
            end_ts =max (start_ts +60 ,min (start_ts +7200 ,now ))
        elif end_ts >now :
            end_ts =max (start_ts +60 ,now )
        return start_ts ,end_ts 
    return None 
_inflight_refresh :dict [str ,threading .Event ]={}
_inflight_lock =threading .Lock ()
def coalesce_refresh (slug :str ,refresh_fn ,timeout =None ):
    with _inflight_lock :
        if slug in _inflight_refresh :
            ev =_inflight_refresh [slug ]
            wait =True 
        else :
            ev =threading .Event ()
            _inflight_refresh [slug ]=ev 
            wait =False 
    if wait :
        ev .wait (timeout =6.0 if timeout is None else timeout )
        return 
    def _run ():
        try :
            refresh_fn ()
        finally :
            with _inflight_lock :
                _inflight_refresh .pop (slug ,None )
            ev .set ()
    t =threading .Thread (target =_run ,daemon =True )
    t .start ()
    if timeout is not None :
        ev .wait (timeout =timeout )
    else :
        t .join ()
class ApiFlowLimiter :
    def __init__ (self ,min_interval_ms :int =200 ,jitter_ms :int =80 ):
        self .min_interval =min_interval_ms /1000.0 
        self .jitter =jitter_ms /1000.0 
        self .lock =threading .Lock ()
        self .last_call =0.0 
    def wait_slot (self ):
        with self .lock :
            now =time .time ()
            target_delay =self .min_interval +random .uniform (0.0 ,self .jitter )
            diff =now -self .last_call 
            if diff <target_delay :
                time .sleep (target_delay -diff )
            self .last_call =time .time ()
global_flow_limiter =ApiFlowLimiter ()
class TsSegmentCache :
    def __init__ (self ,max_mb :int =100 ,max_age_sec :int =180 ):
        self .max_bytes =max_mb *1024 *1024 
        self .max_age =max_age_sec 
        self .lock =threading .Lock ()
        self .cache :dict [str ,tuple [bytes ,dict ,float ]]={}
        self .order =collections .deque ()
        self .curr_bytes =0 
        self .hits =0 
        self .misses =0 
    def get (self ,key :str )->tuple [bytes ,dict ]|None :
        with self .lock :
            item =self .cache .get (key )
            if not item :
                self .misses +=1 
                return None 
            data ,headers ,expire_at =item 
            if time .time ()>expire_at :
                self .cache .pop (key ,None )
                try :
                    self .order .remove (key )
                except ValueError :
                    pass 
                self .curr_bytes -=len (data )
                self .misses +=1 
                return None 
            self .hits +=1 
            return data ,headers 
    def set (self ,key :str ,data :bytes ,headers :dict ):
        with self .lock :
            if len (data )>self .max_bytes :
                return 
            if key in self .cache :
                old =self .cache .pop (key )
                self .curr_bytes -=len (old [0 ])
                try :
                    self .order .remove (key )
                except ValueError :
                    pass 
            now =time .time ()
            while (self .curr_bytes +len (data )>self .max_bytes )and self .order :
                old_key =self .order .popleft ()
                old_val =self .cache .pop (old_key ,None )
                if old_val :
                    self .curr_bytes -=len (old_val [0 ])
            self .cache [key ]=(data ,headers ,now +self .max_age )
            self .order .append (key )
            self .curr_bytes +=len (data )
    def stats (self )->dict :
        with self .lock :
            total =max (1 ,self .hits +self .misses )
            return {
            'count':len (self .cache ),
            'size_mb':round (self .curr_bytes /(1024 *1024 ),2 ),
            'hits':self .hits ,
            'misses':self .misses ,
            'hit_rate':f"{round (self .hits /total *100 ,1 )}%"
            }
global_ts_cache =TsSegmentCache (max_mb =200 )
class ChannelDirectory :
    def __init__ (self ):
        self .lock =threading .Lock ()
        self .channels_meta :dict [str ,dict ]={}
        self .canonical_slugs :list [str ]=[]
        self .load_defaults ()
    def load_defaults (self ):
        self .canonical_slugs .clear ()
        for slug ,name ,sid ,pid ,defn in DEFAULT_CHANNELS :
            grp =get_channel_group (slug )
            tid =TVG_IDS .get (slug ,slug .upper ())
            logo =f"{LOGO_BASE }/{slug }.png"
            self .channels_meta [slug ]={
            'slug':slug ,'name':name ,'sid':sid ,'pid':pid ,'defn':defn ,
            'logo':logo ,'group':grp ,'tvg_id':tid 
            }
            self .canonical_slugs .append (slug )
    def get_meta (self ,slug :str )->dict |None :
        slug =ALIAS_MAP .get (slug .lower (),slug .lower ())
        with self .lock :
            return self .channels_meta .get (slug )
    def all_channels (self )->list [dict ]:
        return self .unique_channels ()
    def unique_channels (self )->list [dict ]:
        with self .lock :
            return [self .channels_meta [s ]for s in self .canonical_slugs if s in self .channels_meta ]
global_channel_dir =ChannelDirectory ()
class LiveTimeline:
    def __init__(self):
        self.source = None
        self.offset = 0
        self.next_sequence = 0
        self.last_first = 0
        self.discontinuity_offset = 0
        self.last_discontinuity = 0
        self.boundary = None
        self.published_request = 0
        self.playlist = ''
        self.origin = ''

    @staticmethod
    def preserve_key_ivs(lines, first):
        implicit_key = None
        added_iv = False
        result = []
        for line in lines:
            if line.startswith('#EXT-X-KEY:'):
                attrs = dict(re.findall(r'(?:^|,)([A-Z0-9-]+)=("[^"]*"|[^,]*)', line.partition(':')[2]))
                if attrs.get('KEYFORMAT', '"identity"') == '"identity"':
                    implicit_key = None
                    if attrs.get('METHOD') != 'NONE' and 'IV' not in attrs:
                        implicit_key = line
                        continue
            if line.startswith('#EXTINF:'):
                if implicit_key:
                    result.append(f'{implicit_key},IV=0x{first:032x}')
                    added_iv = True
                first += 1
            result.append(line)
        if added_iv:
            version = next((i for i, s in enumerate(result) if s.startswith('#EXT-X-VERSION:')), None)
            if version is None:
                result.insert(1, '#EXT-X-VERSION:2')
            elif result[version] == '#EXT-X-VERSION:1':
                result[version] = '#EXT-X-VERSION:2'
        return result

    def publish(self, source, playlist, started, origin):
        if started < self.published_request:
            latest = self.playlist
            if origin != self.origin:
                for path in ('/proxy.ts?=', '/engine_proxy?url=', '/bk/'):
                    latest = latest.replace('\n' + self.origin + path, '\n' + origin + path)
                    latest = latest.replace('URI="' + self.origin + path, 'URI="' + origin + path)
            return self.source, latest

        lines = [line.strip() for line in playlist.splitlines()]
        count = sum(line.startswith('#EXTINF:') for line in lines)
        if not count:
            return source, playlist
        sequence_tag = '#EXT-X-MEDIA-SEQUENCE:'
        disc_tag = '#EXT-X-DISCONTINUITY-SEQUENCE:'
        marker = '#EXT-X-DISCONTINUITY'
        first = next((int(s[len(sequence_tag):]) for s in lines
                      if s.startswith(sequence_tag) and s[len(sequence_tag):].isdigit()), 0)
        disc_first = next((int(s[len(disc_tag):]) for s in lines
                           if s.startswith(disc_tag) and s[len(disc_tag):].isdigit()), 0)
        switched = self.source is not None and (source != self.source or first < self.last_first)
        if switched:
            self.offset = self.next_sequence - first
            self.discontinuity_offset = self.last_discontinuity - disc_first
            first_uri = next((i for i, s in enumerate(lines) if s and not s.startswith('#')), len(lines))
            self.boundary = None if marker in lines[:first_uri] else first
        local_first = first + self.offset
        disc = disc_first + self.discontinuity_offset
        if self.boundary is not None and first > self.boundary:
            disc += 1
        insert_marker = self.boundary == first
        self.next_sequence = max(self.next_sequence, local_first + count)
        self.last_first = first
        self.last_discontinuity = max(self.last_discontinuity, disc + lines.count(marker) + int(insert_marker))
        lines = [s for s in lines if not s.startswith((sequence_tag, disc_tag, '#EXT-X-PLAYLIST-TYPE:'))
                 and s != '#EXT-X-ENDLIST']
        if self.offset and '#EXT-X-KEY:' in playlist:
            lines = self.preserve_key_ivs(lines, first)
        header = [f'{sequence_tag}{local_first}']
        if disc or disc_tag in playlist:
            header.append(f'{disc_tag}{disc}')
        lines[1:1] = header
        if insert_marker:
            seg_idx = next((i for i, s in enumerate(lines) if s.startswith(('#EXTINF:', '#EXT-X-PROGRAM-DATE-TIME:', '#EXT-X-BYTERANGE:', '#EXT-X-KEY:', '#EXT-X-MAP:')) or (s and not s.startswith('#'))), len(lines))
            lines.insert(seg_idx, marker)
        abs_lines = []
        for s in lines:
            if s.startswith('/bk/'):
                s = origin + s
            elif s.startswith('#EXT-X-') and 'URI="/bk/' in s:
                s = s.replace('URI="/bk/', f'URI="{origin}/bk/')
            abs_lines.append(s)
        self.source = source
        self.published_request = started
        self.origin = origin
        self.playlist = '\n'.join(abs_lines) + '\n'
        return source, self.playlist


class Channel :
    def __init__ (self ,slug ,name ,sid ,pid ,defn ):
        self .slug ,self .name ,self .sid ,self .pid ,self .defn =(slug ,name ,sid ,pid ,defn )
        self .lock =threading .Lock ()
        self .segments ={}
        self .order =deque ()
        self .seen_keys =deque (maxlen =2000 )
        self .seq =0 
        self .last_access =0.0 
        self .thread =None 
        self .last_error =''
        self .last_ok =0.0 
        self .mode ='bk'
        self .last_pdt =''
        self .active_sockets :set =set ()
        self .had_client =False 
        self .last_client_left_at =0.0 
        self .bk_urls =[]
        self .bk_headers ={}
        self .bk_segments =collections .OrderedDict ()
        self .bk_urls_time =0.0 
        self .bk_active_url =''
        self .bk_origin_rewrite =None 
        self .bk_playlist =''
        self .bk_window =[]
        self .bk_window_seq =None
        self ._starting =False 
        self .last_built_playlist =''
        self .last_built_time =0.0 
        self.last_built_source = self.mode
        self.timeline = LiveTimeline()

    def register_client (self ,sock )->None :
        if sock is None :
            return
        with self .lock :
            self .active_sockets .add (sock )
            self .had_client =True

    def unregister_client (self ,sock )->None :
        if sock is None :
            return
        with self .lock :
            self .active_sockets .discard (sock )
            if not self .active_sockets :
                self .last_client_left_at =time .monotonic ()

    def has_live_client (self ,grace_sec :float =0.35 )->bool :
        with self .lock :
            if not self .had_client :
                return True
            dead =[s for s in self .active_sockets if _is_socket_closed (s )]
            for s in dead :
                self .active_sockets .discard (s )
            if self .active_sockets :
                return True
            if self .last_client_left_at <=0.0 :
                self .last_client_left_at =time .monotonic ()
            return (time .monotonic ()-self .last_client_left_at )<grace_sec

def defn_label (defn ):
    d =(defn or '').strip ().lower ()
    if d =='fhd':
        return '1080p'
    if d =='shd':
        return '720p'
    return defn or '1080p'

def _bk_stable_segment_id (target_url :str )->str |None :
    try :
        path =urllib .parse .urlsplit (target_url ).path
    except ValueError :
        return None
    m =re .search (r'/([^/?#]+-\d+\.ts)$',path ,re .IGNORECASE )
    return m .group (1 )if m else None
def bk_segment_playlist (ch ,playlist_url :str ,playlist :str ,now :float ,alt_hosts :tuple =(),headers_override :dict |None =None ,stable_keys :bool =False )->str :
    origin =urllib .parse .urlsplit (playlist_url )[:2 ]
    hdrs =dict (headers_override if headers_override is not None else (ch .bk_headers or {}))
    def _build_alts (target_url :str )->tuple :
        if not alt_hosts :
            return ()
        tp =urllib .parse .urlsplit (target_url )
        if tp [:2 ]!=origin :
            return ()
        alts =[]
        for alt_scheme ,alt_netloc in alt_hosts :
            if (alt_scheme ,alt_netloc )!=origin :
                alts .append (urllib .parse .urlunsplit ((alt_scheme ,alt_netloc ,tp .path ,tp .query ,'')))
            if len (alts )>=2 :
                break 
        return tuple (alts )
    def _register (target_url :str )->str :
        if not _is_valid_bk_url (target_url ):
            return target_url 
        seg_hdrs =hdrs if (target_url .startswith ('https://')and urllib .parse .urlsplit (target_url )[:2 ]==origin )else {}
        stable_id =_bk_stable_segment_id (target_url )if stable_keys else None
        if stable_id :
            key =hashlib .sha256 (json .dumps ([ch .slug ,stable_id ,sorted (seg_hdrs .keys ())],sort_keys =True ).encode ('utf-8')).hexdigest ()
        else :
            key =hashlib .sha256 (json .dumps ([target_url ,seg_hdrs ],sort_keys =True ).encode ('utf-8')).hexdigest ()
        ch .bk_segments [key ]=(target_url ,seg_hdrs ,now +IDLE_TIMEOUT ,_build_alts (target_url ))
        ch .bk_segments .move_to_end (key )
        while len (ch .bk_segments )>MAX_SEGS *2 :
            ch .bk_segments .popitem (last =False )
        return f'/bk/{ch .slug }/{key }.ts'
    out =[]
    for line in playlist .splitlines ():
        stripped =line .strip ()
        if stripped .startswith (('#EXT-X-KEY:','#EXT-X-MAP:'))and 'URI="'in line :
            line =re .sub (r'([:,]URI=")([^"]+)(")',lambda m :m [1 ]+_register (m [2 ])+m [3 ],line )
            out .append (line )
        elif stripped .startswith (('http://','https://'))and _is_valid_bk_url (stripped ):
            out .append (_register (stripped ))
        else :
            out .append (line )
    return '\n'.join (out )+('\n'if playlist .endswith ('\n')else '')
def _bk_retry_after_long (exc :urllib .error .HTTPError )->bool :
    ra =exc .headers .get ('Retry-After','')if exc .headers else ''
    return ra .isdigit ()and int (ra )>5
def _bk_first_segment_url (playlist :str )->str |None :
    for line in playlist .splitlines ():
        s =line .strip ()
        if s and not s .startswith ('#'):
            return s 
    return None 
def _bk_all_segment_urls (playlist :str )->list [str ]:
    return [line .strip ()for line in playlist .splitlines ()if line .strip ()and not line .strip ().startswith ('#')]
def _bk_merge_live_window (ch ,proxied :str )->str :
    lines =proxied .splitlines ()
    seq_val =None
    for ln in lines :
        s =ln .strip ()
        if s .startswith ('#EXT-X-MEDIA-SEQUENCE:'):
            raw =s .split (':',1 )[1 ].strip ()
            if raw .isdigit ():
                seq_val =int (raw )
            break
    parsed_segs =[]
    cur_tags =[]
    cur_dur =5.0
    cur_pdt =''
    for ln in lines :
        s =ln .strip ()
        if not s :
            continue
        if s .startswith ('#EXT-X-PROGRAM-DATE-TIME:'):
            cur_pdt =s .split (':',1 )[1 ].strip ()
            cur_tags .append (s )
        elif s .startswith ('#EXTINF:'):
            try :
                cur_dur =float (s [8 :].split (',',1 )[0 ].strip ())
            except ValueError :
                cur_dur =5.0
            cur_tags .append (s )
        elif s .startswith (('#EXT-X-DISCONTINUITY','#EXT-X-KEY:','#EXT-X-MAP:','#EXT-X-BYTERANGE:')):
            cur_tags .append (s )
        elif not s .startswith ('#'):
            cur_tags .append (s )
            parsed_segs .append ((s ,cur_dur ,cur_pdt ,cur_tags ))
            cur_tags =[]
            cur_dur =5.0
            cur_pdt =''
    if not parsed_segs :
        return proxied
    if len (parsed_segs )==1 and seq_val is None and not ch .bk_window :
        return proxied
    if not ch .bk_window :
        for idx ,(seg_uri ,dur ,pdt ,seg_lines )in enumerate (parsed_segs ):
            s_num =(seq_val +idx )if seq_val is not None else idx
            ch .bk_window .append ((seg_uri ,s_num ,dur ,pdt ,seg_lines ))
        ch .bk_window_seq =ch .bk_window [0 ][1 ]
        return proxied
    last_seq =ch .bk_window [-1 ][1 ]
    first_seq =ch .bk_window [0 ][1 ]
    if seq_val is not None and (seq_val +len (parsed_segs )<=first_seq or seq_val -last_seq >30 ):
        ch .bk_window .clear ()
        for idx ,(seg_uri ,dur ,pdt ,seg_lines )in enumerate (parsed_segs ):
            ch .bk_window .append ((seg_uri ,seq_val +idx ,dur ,pdt ,seg_lines ))
        ch .bk_window_seq =ch .bk_window [0 ][1 ]
        return proxied
    existing_uris ={item [0 ]for item in ch .bk_window }
    existing_pdts ={item [3 ]for item in ch .bk_window if item [3 ]}
    updated_map ={seg_uri :(dur ,pdt ,seg_lines )for seg_uri ,dur ,pdt ,seg_lines in parsed_segs }
    for idx ,item in enumerate (ch .bk_window ):
        if item [0 ]in updated_map :
            nd ,npdt ,nlines =updated_map [item [0 ]]
            ch .bk_window [idx ]=(item [0 ],item [1 ],nd ,npdt ,nlines )
    added =False
    for idx ,(seg_uri ,dur ,pdt ,seg_lines )in enumerate (parsed_segs ):
        s_num =(seq_val +idx )if seq_val is not None else (ch .bk_window [-1 ][1 ]+1 )
        if seg_uri in existing_uris :
            continue
        if pdt and pdt in existing_pdts :
            continue
        if seq_val is not None and s_num <=last_seq :
            continue
        ch .bk_window .append ((seg_uri ,s_num ,dur ,pdt ,seg_lines ))
        existing_uris .add (seg_uri )
        if pdt :
            existing_pdts .add (pdt )
        added =True
    max_win =max (12 ,len (parsed_segs ))
    if len (ch .bk_window )>max_win :
        ch .bk_window =ch .bk_window [-max_win :]
    if not added and len (ch .bk_window )==len (parsed_segs )and ch .bk_window [0 ][1 ]==seq_val :
        return proxied
    target =max (6 ,max ((int (item [2 ]+0.5 )for item in ch .bk_window )))
    out =['#EXTM3U','#EXT-X-VERSION:3',f'#EXT-X-TARGETDURATION:{target }',f'#EXT-X-MEDIA-SEQUENCE:{ch .bk_window [0 ][1 ]}']
    for _uri ,_snum ,_dur ,_pdt ,seg_lines in ch .bk_window :
        out .extend (seg_lines )
    return '\n'.join (out )+'\n'
def _bk_validate_first_segment (seg_url :str ,playlist_url :str ,headers :dict |None ,alt_hosts :tuple =(),lightweight :bool =False )->tuple [bool ,str |tuple [str ,str ]]:
    origin =urllib .parse .urlsplit (playlist_url )[:2 ]
    seg_hdrs =dict (headers )if (headers and seg_url .startswith ('https://')and urllib .parse .urlsplit (seg_url )[:2 ]==origin )else {}
    targets =[(seg_url ,seg_hdrs )]
    alt_penalized =False 
    if alt_hosts :
        sp =urllib .parse .urlsplit (seg_url )
        if sp [:2 ]==origin :
            alt_scheme ,alt_netloc =alt_hosts [0 ]
            if (alt_scheme ,alt_netloc )!=origin :
                alt_penalized =_bk_is_host_penalized ((alt_scheme ,alt_netloc ))
                alt_seg_url =urllib .parse .urlunsplit ((alt_scheme ,alt_netloc ,sp .path ,sp .query ,''))
                if 'playback-cdn'in alt_netloc .lower ()and seg_hdrs :
                    targets .append ((alt_seg_url ,seg_hdrs ))
                    if not alt_penalized :
                        targets .append ((alt_seg_url ,seg_hdrs ))
                else :
                    targets .append ((alt_seg_url ,{}))
                    if seg_hdrs and not alt_penalized :
                        targets .append ((alt_seg_url ,seg_hdrs ))
    targets .append ((seg_url ,seg_hdrs ))
    targets =targets [:(2 if alt_penalized else (3 if alt_hosts else 2 ))]
    last_err ='segment validation failed'
    real_up =(_bk_http_open is _ORIG_BK_HTTP_OPEN and bk_playurls is _ORIG_BK_PLAYURLS and urllib .request .urlopen is _ORIG_URLOPEN )
    for att ,(probe_url ,probe_hdrs )in enumerate (targets ):
        try :
            if lightweight :
                probe_range ='bytes=0-32767'if real_up else None 
                status ,hdrs ,_final ,data =_bk_http_open (probe_url ,probe_hdrs ,'*/*','GET',timeout =(4.0 if (att ==0 and not alt_hosts )else 2.8 ),range_header =probe_range ,probe_bytes =32768 )
            else :
                status ,hdrs ,_final ,data =_bk_http_open (probe_url ,probe_hdrs ,'*/*','GET',timeout =(2.8 if (att ==0 and alt_hosts )else 3.5 ))
            ctype =(hdrs .get ('Content-Type')or '').lower ()
            min_ts_len =(16384 if lightweight else 32768 )if real_up else 1 
            if status in (200 ,206 )and data and len (data )>=min_ts_len and not ctype .startswith ('text/html')and (not seg_url .lower ().split ('?',1 )[0 ].endswith ('.ts')or data [0 ]==0x47 ):
                _bk_clear_host_slow (probe_url )
                if not lightweight :
                    out_h ={'Content-Type':hdrs .get ('Content-Type','video/mp2t'),'Content-Length':str (len (data ))}
                    global_ts_cache .set (probe_url ,data ,out_h )
                    if probe_url !=seg_url :
                        global_ts_cache .set (seg_url ,data ,out_h )
                return True ,urllib .parse .urlsplit (probe_url )[:2 ]
            if real_up and data and len (data )<min_ts_len :
                _bk_mark_host_slow (probe_url )
            last_err =f'invalid segment status={status } ctype={ctype } len={len (data )}'
        except urllib .error .HTTPError as e :
            last_err =f'HTTPError: HTTP {e .code }'
            long_ra =_bk_retry_after_long (e )
            e .close ()
            if e .code not in (403 ,429 ,500 ,502 ,503 ,504 )or long_ra :
                return False ,last_err 
        except http .client .IncompleteRead as e :
            if lightweight and e .partial and len (e .partial )>=16384 and (not seg_url .lower ().split ('?',1 )[0 ].endswith ('.ts')or e .partial [0 ]==0x47 ):
                _bk_clear_host_slow (probe_url )
                return True ,urllib .parse .urlsplit (probe_url )[:2 ]
            _bk_mark_host_slow (probe_url )
            last_err =f'IncompleteRead: {e }'
        except (http .client .HTTPException ,OSError )as e :
            _bk_mark_host_slow (probe_url )
            last_err =f'{type (e ).__name__ }: {e }'
        if att <len (targets )-1 :
            time .sleep (0.15 )
    return False ,last_err 
def _bk_alt_hosts (urls :list [str ],chosen_url :str )->tuple :
    cp =urllib .parse .urlsplit (chosen_url )
    c_prefix =cp .path .strip ('/').split ('/',1 )[0 ]
    alts =[]
    for other in urls :
        op =urllib .parse .urlsplit (other )
        if op .scheme =='https'and op .netloc and op [:2 ]!=cp [:2 ]:
            o_prefix =op .path .strip ('/').split ('/',1 )[0 ]
            if o_prefix ==c_prefix and (op .scheme ,op .netloc )not in alts :
                alts .append ((op .scheme ,op .netloc ))
    return tuple (alts )
_bk_near_live_until =0.0 
_device_transport_fails =0 
_device_transport_cooldown_until =0.0 
_latest_live_slug =''
_last_catchup_at =0.0 
_active_fg_refreshes =0 
_active_fg_lock =threading .Lock ()
def bk_refresh (ch ,is_foreground :bool =True ,force_timeshift_live :bool =False ):
    global _bk_near_live_until 
    now =time .time ()
    freshly_fetched =False 
    was_ts =bool (getattr (ch ,'bk_timeshift_live',False ))and bk_playurls is _ORIG_BK_PLAYURLS 
    if force_timeshift_live or (was_ts and (not is_foreground )and (now -ch .bk_urls_time >=12.0 )):
        used_timeshift =True 
        ch .bk_urls ,ch .bk_headers =_unpack_bk_playurls (bk_playurls (ch .sid ,ch .pid ,ch .defn ,wait_limit =False ,playbacktime =max (1 ,int (now )-20 )))
        ch .bk_urls_time =now 
        ch .bk_origin_rewrite =None 
        freshly_fetched =True 
    elif was_ts and (not is_foreground )and ch .bk_urls :
        used_timeshift =True 
    elif now -ch .bk_urls_time >BK_LIVE_URL_TTL or not ch .bk_urls :
        used_timeshift =False 
        ch .bk_urls ,ch .bk_headers =_unpack_bk_playurls (bk_playurls (ch .sid ,ch .pid ,ch .defn ))
        ch .bk_urls_time =now 
        ch .bk_origin_rewrite =None 
        freshly_fetched =True 
        log (f'[{ch .slug }] bkliveinfo 备用通道就绪 ({len (ch .bk_urls )} 地址)',min_interval =60.0 )
    else :
        used_timeshift =was_ts 
    last_err =''
    retryable =False 
    dev_transport_ok =not isinstance (resolver ,Resolver )or time .monotonic ()>=_device_transport_cooldown_until 
    has_dev_fallback =(not force_timeshift_live )and dev_transport_ok and (ch .slug in active_backend_channels and resolver_ready ()and resolver is not None and not resolver .is_channel_in_cooldown (ch .slug ))
    max_rounds =3 if force_timeshift_live else ((2 if has_dev_fallback else 6 )if is_foreground else 2 )
    deadline =time .monotonic ()+(10.5 if force_timeshift_live else ((3.0 if has_dev_fallback else 12.5 )if is_foreground else 6.0 ))
    for round_idx in range (max_rounds ):
        if round_idx >0 :
            if not retryable or time .monotonic ()>=deadline :
                break 
            try :
                use_ts =force_timeshift_live or used_timeshift or (bk_playurls is _ORIG_BK_PLAYURLS and ((round_idx >=1 and '403'in last_err )or (round_idx >=2 and any ((t in last_err for t in ('TimeoutError','IncompleteRead','timed out'))))))
                req_pt =max (1 ,int (time .time ())-20 )if use_ts else 0 
                ch .bk_urls ,ch .bk_headers =_unpack_bk_playurls (bk_playurls (ch .sid ,ch .pid ,ch .defn ,wait_limit =False ,playbacktime =req_pt ))
                used_timeshift =bool (use_ts )
                ch .bk_urls_time =time .time ()
                ch .bk_origin_rewrite =None 
                freshly_fetched =True 
                log (f'[{ch .slug }] {defn_label (ch .defn )} 轮换 BK 线路重拉 ({len (ch .bk_urls )} 地址)',min_interval =10.0 )
            except Exception as exc :
                last_err ='%s: %s'%(type (exc ).__name__ ,exc )
                break 
        retryable =False 
        skip_round =False 
        urls_list =_prefer_bk_playback_urls (list (ch .bk_urls ))
        for u in urls_list :
            if skip_round or (time .monotonic ()>=deadline and last_err ):
                break 
            alt_hosts =_bk_alt_hosts (urls_list ,u )
            for inner_try in range (2 ):
                try :
                    pl =fetch_abs_playlist (u ,headers =ch .bk_headers ,timeout =2.2 if used_timeshift else (1.8 if round_idx <max_rounds -1 else 2.5 ))
                    if not pl .lstrip ().startswith ('#EXTM3U')or '#EXTINF:'not in pl :
                        last_err ='invalid bk playlist'
                        break 
                    need_probe =(not ch .bk_playlist )or (u !=getattr (ch ,'bk_active_url',''))
                    chosen_u =u
                    next_rewrite =getattr (ch ,'bk_origin_rewrite',None )
                    if need_probe :
                        next_rewrite =None 
                        seg_urls =_bk_all_segment_urls (pl )
                        first_seg =seg_urls [0 ]if seg_urls else None
                        if first_seg and _is_valid_bk_url (first_seg ):
                            use_light =bool (ch .bk_playlist )or used_timeshift or (bk_playurls is _ORIG_BK_PLAYURLS and _bk_http_open is _ORIG_BK_HTTP_OPEN and urllib .request .urlopen is _ORIG_URLOPEN )
                            if use_light :
                                ok_seg ,seg_err =_bk_validate_first_segment (first_seg ,u ,ch .bk_headers ,alt_hosts =alt_hosts ,lightweight =True )
                            else :
                                ok_seg ,seg_err =_bk_validate_first_segment (first_seg ,u ,ch .bk_headers ,alt_hosts =alt_hosts )
                            if not ok_seg and len (seg_urls )>=2 and 'HTTP 403'in str (seg_err ):
                                last_seg =seg_urls [-1 ]
                                if _is_valid_bk_url (last_seg ):
                                    if use_light :
                                        ok_seg ,seg_err =_bk_validate_first_segment (last_seg ,u ,ch .bk_headers ,alt_hosts =alt_hosts ,lightweight =True )
                                    else :
                                        ok_seg ,seg_err =_bk_validate_first_segment (last_seg ,u ,ch .bk_headers ,alt_hosts =alt_hosts )
                            if not ok_seg :
                                last_err =seg_err or 'bk first segment invalid'
                                retryable =True 
                                break 
                            if isinstance (seg_err ,tuple )and len (seg_err )==2 :
                                u_parts =urllib .parse .urlsplit (u )[:2 ]
                                if seg_err !=u_parts :
                                    chosen_u =_replace_url_origin (u ,seg_err [0 ],seg_err [1 ])
                                    next_rewrite =(f'{u_parts [0 ]}://{u_parts [1 ]}',f'{seg_err [0 ]}://{seg_err [1 ]}')
                                    pl =pl .replace (next_rewrite [0 ],next_rewrite [1 ])
                                    alt_hosts =_bk_alt_hosts (urls_list ,chosen_u )
                    elif next_rewrite and len (next_rewrite )==2 and next_rewrite [0 ]in pl :
                        pl =pl .replace (next_rewrite [0 ],next_rewrite [1 ])
                    with ch .lock :
                        ch .mode ='bk'
                        proxied =bk_segment_playlist (ch ,chosen_u ,pl ,time .monotonic (),alt_hosts =alt_hosts ,stable_keys =True )
                        merged =_bk_merge_live_window (ch ,proxied )
                        ch .bk_active_url =chosen_u 
                        ch .bk_origin_rewrite =next_rewrite 
                        ch .bk_timeshift_live =bool (used_timeshift )
                        ch .bk_urls =[chosen_u ]+[x for x in ch .bk_urls if x !=chosen_u ]
                        if used_timeshift and bk_playurls is _ORIG_BK_PLAYURLS :
                            _bk_near_live_until =time .monotonic ()+300.0 
                        ch .bk_playlist =merged 
                        ch .last_error =''
                    return True 
                except urllib .error .HTTPError as e :
                    last_err ='HTTPError: HTTP %s'%e .code 
                    long_ra =_bk_retry_after_long (e )
                    e .close ()
                    can_retry =e .code in (403 ,429 ,500 ,502 ,503 ,504 )and not long_ra 
                    if can_retry :
                        retryable =True 
                    if can_retry and inner_try ==0 and not alt_hosts and time .monotonic ()<deadline :
                        time .sleep (0.2 )
                        continue 
                    break 
                except (http .client .IncompleteRead ,TimeoutError ,socket .timeout )as e :
                    _bk_mark_host_slow (u )
                    last_err ='%s: %s'%(type (e ).__name__ ,e )
                    retryable =True 
                    if u ==urls_list [-1 ]:
                        skip_round =True 
                    break 
                except (http .client .HTTPException ,OSError )as e :
                    _bk_mark_host_slow (u )
                    last_err ='%s: %s'%(type (e ).__name__ ,e )
                    retryable =True 
                    if inner_try ==0 and time .monotonic ()<deadline :
                        time .sleep (0.2 )
                        continue 
                    break 
                except Exception as e :
                    last_err ='%s: %s'%(type (e ).__name__ ,e )
                    break 
        if round_idx ==0 and not freshly_fetched :
            retryable =True 
    ch .bk_urls =[]
    ch .bk_headers ={}
    ch .bk_active_url =''
    ch .bk_origin_rewrite =None 
    ch .bk_timeshift_live =False 
    ch .bk_urls_time =0 
    raise RuntimeError (last_err [:120 ]or 'bk playlist failed')
_ORIG_BK_REFRESH =bk_refresh 
def refresh_once (ch ,is_foreground :bool =True ):
    global _active_fg_refreshes 
    if is_foreground :
        with _active_fg_lock :
            _active_fg_refreshes +=1 
    try :
        ok =bk_refresh (ch )if is_foreground else bk_refresh (ch ,is_foreground =False )
        if ok :
            ch .last_ok =time .time ()
        return ok 
    except Exception as e :
        ch .last_error =('%s: %s'%(type (e ).__name__ ,e ))[:120 ]
        log (f'[{ch .slug }] {defn_label (ch .defn )} 刷新异常: {ch .last_error }',min_interval =15.0 )
        return False 
    finally :
        if is_foreground :
            with _active_fg_lock :
                _active_fg_refreshes =max (0 ,_active_fg_refreshes -1 )
def refresh_loop (ch ):
    log (f'[{ch .slug }] {defn_label (ch .defn )} 后台拉取启动 [{ch .mode }]',min_interval =10.0 )
    fails =0 
    step =BK_REFRESH_INTERVAL if ch .mode =='bk'else REFRESH_INTERVAL
    if time .time ()-ch .last_ok <step :
        build_playlist (ch ,holdback =True )
        time .sleep (step )
    while time .time ()-ch .last_access <(BK_LOOP_IDLE_SEC if (not _latest_live_slug or ch .slug ==_latest_live_slug )else 6.0 ):
        if _active_catchup_count >0 or _active_fg_refreshes >0 or (time .monotonic ()-_last_catchup_at <12.0 ):
            time .sleep (1.0 )
            continue 
        if ch .slug in active_backend_channels and resolver is not None and ch .timeline .source =='device':
            if not resolver .is_channel_in_cooldown (ch .slug ):
                time .sleep (step )
                continue 
        ok =refresh_once (ch ,is_foreground =False )
        if ok :
            build_playlist (ch ,holdback =True )
        fails =0 if ok else fails +1 
        step =BK_REFRESH_INTERVAL if ch .mode =='bk'else REFRESH_INTERVAL
        time .sleep (step if fails <3 else 15 )
    log (f'[{ch .slug }] 空闲超时，已停止后台拉取',min_interval =10.0 )
def ensure_channel (ch ):
    now =time .time ()
    ch .last_access =now 
    wait_only =False 
    with ch .lock :
        if ch ._starting :
            wait_only =True 
        else :
            thread_dead =ch .thread is None or not ch .thread .is_alive ()
            stale_limit =IDLE_TIMEOUT if not thread_dead else BK_LOOP_IDLE_SEC 
            cache_stale =now -ch .last_ok >stale_limit or (not ch .segments and (not ch .bk_playlist ))
            if cache_stale :
                ch .segments .clear ()
                ch .order .clear ()
                ch .seen_keys .clear ()
                ch .last_pdt =''
                ch .bk_playlist =''
                ch .bk_window .clear ()
                ch .bk_window_seq =None
                need_fetch =True 
            else :
                need_fetch =False 
            if need_fetch or thread_dead :
                ch ._starting =True 
            else :
                return 
    if wait_only :
        coalesce_refresh (ch .slug ,lambda :refresh_once (ch ,is_foreground =True ),timeout =20.0 )
        return 
    try :
        if need_fetch :
            coalesce_refresh (ch .slug ,lambda :refresh_once (ch ,is_foreground =True ),timeout =20.0 )
        with ch .lock :
            has_data =bool (ch .segments or ch .bk_playlist )
        if thread_dead and has_data :
            ch .thread =threading .Thread (target =refresh_loop ,args =(ch ,),daemon =True )
            ch .thread .start ()
    finally :
        with ch .lock :
            ch ._starting =False 
def build_playlist (ch ,holdback :bool =True ):
    with ch .lock :
        if ch .mode =='bk':
            res =ch .bk_playlist or None 
            if res :
                ch .last_built_playlist =res 
                ch.last_built_source = 'bk'
                ch .last_built_time =time .time ()
            return res 
        keys =list (ch .order )[-15 :]
        segs =[ch .segments [k ]for k in keys if k in ch .segments ]
    if not segs :
        return None 
    if holdback and len (segs )>=4 :
        display_segs =segs [:-1 ]
    else :
        display_segs =segs 
    target =max (6 ,max ((int (s [1 ]+0.5 )for s in display_segs )))
    out =['#EXTM3U','#EXT-X-VERSION:3','#EXT-X-TARGETDURATION:%d'%target ,'#EXT-X-MEDIA-SEQUENCE:%d'%display_segs [0 ][0 ]]
    for _ ,dur ,pdt ,url in display_segs :
        if pdt :
            out .append ('#EXT-X-PROGRAM-DATE-TIME:'+pdt )
        out .append ('#EXTINF:%.3f,'%dur )
        out .append (url )
    res ='\n'.join (out )+'\n'
    with ch .lock :
        ch .last_built_playlist =res 
        ch.last_built_source = 'bk'
        ch .last_built_time =time .time ()
    return res 
def trigger_background_refresh (ch ):
    with _inflight_lock :
        if ch .slug in _inflight_refresh :
            return 
    def _do ():
        if refresh_once (ch ):
            build_playlist (ch ,holdback =True )
    threading .Thread (target =coalesce_refresh ,args =(ch .slug ,_do ),daemon =True ).start ()
CHANNEL_MAP :dict [str ,Channel ]={c [0 ]:Channel (*c )for c in DEFAULT_CHANNELS }
server_port :int =8767 
server_start_time =time .time ()
resolver :Resolver |None =None 
_resolver_ready :bool =False 
_resolver_lock =threading .Lock ()
def resolver_ready ()->bool :
    with _resolver_lock :
        return _resolver_ready 
def set_resolver_ready (ready :bool )->None :
    global _resolver_ready 
    with _resolver_lock :
        _resolver_ready =ready 
_last_channel_request :dict [str ,float ]={}
_last_channel_request_lock =threading .Lock ()
def get_channel_instance (slug :str )->Channel |None :
    slug =normalize_channel (slug )
    canonical =ALIAS_MAP .get (slug ,slug )
    if canonical in CHANNEL_MAP :
        return CHANNEL_MAP [canonical ]
    meta =global_channel_dir .get_meta (canonical )
    if meta :
        ch =Channel (meta ['slug'],meta ['name'],meta ['sid'],meta ['pid'],meta ['defn'])
        CHANNEL_MAP [canonical ]=ch 
        return ch 
    return None 
engine_port =8787 
_engine_disabled =False 
_engine_probe_state =(False ,0.0 )
ALLOWED_ENGINE_PROXY_SUFFIXES =('.cctv.cn','.cctv.com','.cctv.com.cn','.cctvpic.com','.citvc.com','.yangshipin.cn','.cntv.cn','.cntv.com','.cgtn.com','.qqlive.com','.myqcloud.com','.gtimg.cn','.smtcdns.net','.smtcdns.com','.tcdnlive.com','.txlivecdn.com','.tcdnos.com','.tcdnos.net','.dnsv1.com','.apdcdn.com','.ovscdns.net','.ovscdns.com','.dayugslb.com','.cdntips.com','.cdntips.net','.qcloudcdn.com','.alicdn.com','.alikunlun.com','.alikunlun.net','.wscdns.com','.wsdvs.com','.wsglb0.com','.lxdns.com','.chinanetcenter.com','.bdydns.com','.bcelive.com','.ksyungslb.com','.ks-cdn.com','.ksyuncdn.com','.myhwcdn.com','.hwcdn.net','.hc-cdn.com','.hc-cdn.cn','.volccdn.com','.bytefcdn.com','.volcvideo.com','.jdgslb.com','.ctyuncdn.cn','.ctdns.cn','.cdnhwc1.com','.cdnhwc2.com','.cdnhwc3.com','.kunluncan.com','.kunlunaq.com','.kunlunar.com','.ourdvs.com','.chinacache.net','.wangsu.com','.tlivecloud.com')
def _is_engine_available ()->bool :
    global _engine_probe_state 
    if _engine_disabled :
        return False 
    if companion_proc is not None and companion_proc .poll ()is None :
        return True 
    now =time .monotonic ()
    cached_ok ,checked_at =_engine_probe_state 
    if now -checked_at <10.0 :
        return cached_ok 
    ok =is_port_listening (engine_port )
    _engine_probe_state =(ok ,now )
    return ok 
def _is_safe_engine_proxy_url (target :str ,_depth :int =0 )->bool :
    if _depth >2 :
        return False 
    try :
        parsed =urllib .parse .urlsplit (target )
    except ValueError :
        return False 
    if parsed .scheme not in ('http','https'):
        return False 
    host =(parsed .hostname or '').lower ()
    if not host :
        return False 
    if host in ('127.0.0.1','localhost'):
        if parsed .port !=engine_port or not parsed .path .startswith ('/segment'):
            return False 
        qs =urllib .parse .parse_qs (parsed .query )
        inner =qs .get ('url',[None ])[0 ]
        return bool (inner )and _is_safe_engine_proxy_url (inner ,_depth +1 )
    return any ((host ==s [1 :]or host .endswith (s )for s in ALLOWED_ENGINE_PROXY_SUFFIXES ))
def _is_allowed_ts_proxy_url (target :str ,resolver_obj )->bool :
    try :
        parsed =urllib .parse .urlsplit (target )
    except ValueError :
        return False 
    if parsed .scheme not in ('http','https'):
        return False 
    host =(parsed .hostname or '').lower ()
    if not host or host in ('localhost','127.0.0.1','::1')or host .endswith ('.localhost'):
        return False 
    try :
        ip =ipaddress .ip_address (host )
        if ip .is_private or ip .is_loopback or ip .is_link_local or ip .is_multicast or ip .is_reserved or ip .is_unspecified :
            return False 
    except ValueError :
        pass 
    if any (host ==s [1 :]or host .endswith (s )for s in ALLOWED_ENGINE_PROXY_SUFFIXES ):
        return True 
    if resolver_obj is not None :
        with resolver_obj .state_lock :
            if host in getattr (resolver_obj .state ,'allowed_ts_hosts',()):
                return True 
            for entry in resolver_obj .state .cache .values ():
                entry_host =(entry .final_host or url_host (entry .final_url )).lower ()
                if entry_host and entry_host ==host :
                    return True 
    return False 
def fetch_upstream_engine_playlist (canonical :str ,host :str ,proto :str ='http')->str |None :
    global engine_port 
    scheme =proto if proto in ('http','https')else 'http'
    for u in (f'http://127.0.0.1:{engine_port }/live/{canonical }.m3u8',f'http://127.0.0.1:{engine_port }/{canonical }.m3u8'):
        try :
            req =urllib .request .Request (u ,headers ={'User-Agent':UA })
            with loopback_opener.open(req, timeout=10.0) as resp:
                if resp .status ==200 :
                    text =resp .read ().decode ('utf-8',errors ='ignore')
                    if '#EXTM3U'in text :
                        base_prefix =f'{scheme }://{host }/engine_proxy?url='
                        out_lines =[]
                        for line in text .splitlines ():
                            line_str =line .strip ()
                            if not line_str :
                                continue 
                            if line_str .startswith ('#'):
                                if line_str .startswith ('#EXT-X-')and 'URI="'in line_str :
                                    line_str =re .sub (r'([:,]URI=")([^"]+)(")',lambda m :m [1 ]+urllib .parse .urljoin (u ,m [2 ])+m [3 ],line_str )
                                out_lines .append (line_str )
                            else :
                                if line_str .startswith ('http://')or line_str .startswith ('https://'):
                                    full_target =line_str 
                                else :
                                    full_target =urllib .parse .urljoin (u ,line_str )
                                out_lines .append (base_prefix +urllib .parse .quote (full_target ,safe =''))
                        return '\n'.join (out_lines )+'\n'
        except Exception :
            pass 
    return None 
class Handler (BaseHTTPRequestHandler ):
    server_version = f'ysp-live/{__version__}'
    timeout = 30
    def log_message (self ,fmt ,*args ):
        pass 
    def _send (self ,code ,body ,ctype ='text/plain; charset=utf-8',head_only =False ,extra_headers =None ):
        data =body .encode ('utf-8')if isinstance (body ,str )else body 
        try :
            self .send_response (code )
            self .send_header ('Content-Type',ctype )
            self .send_header ('Content-Length',str (len (data )))
            self .send_header ('Access-Control-Allow-Origin','*')
            self .send_header ('Cache-Control','no-cache, no-store, max-age=0')
            if extra_headers :
                for k ,v in extra_headers .items ():
                    self .send_header (k ,v )
            self .end_headers ()
            if not head_only :
                self .wfile .write (data )
        except ConnectionError :
            pass 
    def do_HEAD (self ):
        self .do_GET (head_only =True )
    def send_live_playlist(self, ch, source, playlist, head_only, cached=False):
        headers = {'X-SWR': 'HIT'} if cached else {}
        raw_proto = self.headers.get('X-Forwarded-Proto', 'http').split(',')[0].strip().lower()
        scheme = raw_proto if raw_proto in ('http', 'https') else 'http'
        host_hdr = header_value_clean(self.headers.get('Host', f'localhost:{server_port}')).strip() or f'localhost:{server_port}'
        origin = f"{scheme}://{host_hdr}"
        with ch.lock:
            previous = ch.timeline.source
            source, playlist = ch.timeline.publish(source, playlist, self.live_request_started, origin)
            upgraded = previous in ('bk', 'engine') and ch.timeline.source == 'device'
        if upgraded:
            log(f'[{ch.slug}] 直播播放列表已自动切换到高码率')
        headers['X-YSP-Source'] = source
        self._send(200, playlist, 'application/vnd.apple.mpegurl', head_only=head_only, extra_headers=headers)

    def _send_bk_segment (self ,slug :str ,key :str ,head_only :bool ):
        ch =CHANNEL_MAP .get (slug )
        seg =None 
        if ch :
            ch .last_access =time .time ()
            with ch .lock :
                seg =ch .bk_segments .get (key )
        if not seg or time .monotonic ()>=seg [2 ]:
            self ._send (404 ,'分片已过期或不存在\n',head_only =head_only )
            return 
        seg_url ,seg_headers ,_expire_at ,*rest =seg 
        alt_urls =rest [0 ]if rest else ()
        range_header =self .headers .get ('Range')
        bk_cache_key =f'bkseg:{slug }:{key }'
        if not range_header and not head_only :
            cached_item =global_ts_cache .get (seg_url )or global_ts_cache .get (bk_cache_key )
            if cached_item is not None :
                cached_bytes ,cached_headers =cached_item 
                try :
                    self .send_response (200 )
                    has_cl =False 
                    for k ,v in cached_headers .items ():
                        if k .lower ()=='content-length':
                            has_cl =True 
                        self .send_header (k ,v )
                    if not has_cl :
                        self .send_header ('Content-Length',str (len (cached_bytes )))
                    self .send_header ('X-Cache','HIT-RAM')
                    self .send_header ('Access-Control-Allow-Origin','*')
                    self .send_header ('Cache-Control','public, max-age=300')
                    self .end_headers ()
                    self .wfile .write (cached_bytes )
                    return 
                except ConnectionError :
                    return 
        delays =(0.1 ,0.2 ,0.3 ,0.4 )
        method ='HEAD'if head_only else 'GET'
        targets =[(seg_url ,seg_headers )]
        for alt_u in alt_urls :
            if 'playback-cdn'in alt_u .lower ()and seg_headers :
                targets .append ((alt_u ,seg_headers ))
                targets .append ((alt_u ,{}))
            else :
                targets .append ((alt_u ,{}))
                if seg_headers :
                    targets .append ((alt_u ,seg_headers ))
        while len (targets )<5 :
            targets .append ((seg_url ,seg_headers ))
        targets =sorted (targets [:5 ],key =lambda item :1 if _bk_is_host_penalized (urllib .parse .urlsplit (item [0 ])[:2 ])else 0 )
        unique_seg_hosts =max (1 ,len ({urllib .parse .urlsplit (tu )[:2 ]for tu ,_ in targets }))
        saw_incomplete =False 
        real_up_seg =(_bk_http_open is _ORIG_BK_HTTP_OPEN and bk_playurls is _ORIG_BK_PLAYURLS and urllib .request .urlopen is _ORIG_URLOPEN )
        for attempt ,(target_u ,target_hdrs )in enumerate (targets ):
            if attempt >0 and _is_socket_closed (self .connection ):
                return 
            try :
                seg_timeout =2.5 if head_only else (3.5 if (attempt ==0 and unique_seg_hosts >1 )else (6.0 if attempt <len (targets )-1 else 10.0 ))
                if attempt >=unique_seg_hosts and saw_incomplete and not range_header and not head_only and _bk_http_open is _ORIG_BK_HTTP_OPEN :
                    status ,resp_headers ,_final_u ,data =_bk_fetch_ts_via_ranges (target_u ,target_hdrs ,timeout =5.0 )
                else :
                    status ,resp_headers ,_final_u ,data =_bk_http_open (target_u ,target_hdrs ,'*/*',method ,timeout =seg_timeout ,range_header =range_header )
                pass_headers ={}
                for k ,v in resp_headers .items ():
                    if k .lower ()in ('content-type','content-range','accept-ranges','content-length'):
                        pass_headers [k ]=v 
                if head_only :
                    self ._send (status ,b'',resp_headers .get ('Content-Type','video/mp2t'),head_only =True ,extra_headers =pass_headers )
                    return 
                ctype =(resp_headers .get ('Content-Type')or '').lower ()
                too_short =(real_up_seg and status ==200 and not range_header and len (data )<32768 )
                if not data or too_short or (status ==200 and ctype .startswith ('text/html')):
                    if too_short :
                        _bk_mark_host_slow (target_u )
                        saw_incomplete =True 
                    if attempt <len (targets )-1 :
                        time .sleep (delays [attempt ])
                        continue 
                    self ._send (502 ,'BK 视频分片响应无效\n',head_only =False )
                    return 
                _bk_clear_host_slow (target_u ) 
                out_headers ={k :v for k ,v in pass_headers .items ()if k .lower ()!='content-length'}
                out_headers .setdefault ('Content-Type','video/mp2t')
                out_headers ['Content-Length']=str (len (data ))
                if status ==200 and not range_header :
                    global_ts_cache .set (seg_url ,data ,out_headers )
                    global_ts_cache .set (bk_cache_key ,data ,out_headers )
                try :
                    self .send_response (status )
                    for k ,v in out_headers .items ():
                        self .send_header (k ,v )
                    self .send_header ('X-Cache','MISS-UPSTREAM')
                    self .send_header ('Access-Control-Allow-Origin','*')
                    self .send_header ('Cache-Control','public, max-age=300')
                    self .end_headers ()
                    self .wfile .write (data )
                except ConnectionError :
                    pass 
                return 
            except urllib .error .HTTPError as exc :
                with exc :
                    try :
                        exc .read ()
                    except Exception :
                        pass 
                    ra =exc .headers .get ('Retry-After','')if exc .headers else ''
                    if exc .code in (403 ,429 ,500 ,502 ,503 ,504 )and attempt <len (targets )-1 and not _bk_retry_after_long (exc ):
                        time .sleep (delays [attempt ])
                        continue 
                    log (f'[{slug }] BK 视频分片 HTTP {exc .code }',min_interval =15 )
                    extra ={'Retry-After':ra }if ra else None 
                    self ._send (exc .code ,f'BK 视频分片 HTTP {exc .code }\n',head_only =head_only ,extra_headers =extra )
                    return 
            except (http .client .HTTPException ,OSError )as exc :
                if isinstance (exc ,http .client .IncompleteRead ):
                    saw_incomplete =True 
                if attempt <len (targets )-1 :
                    time .sleep (delays [attempt ])
                    continue 
                log (f'[{slug }] BK 视频分片读取失败: {type (exc ).__name__ }',min_interval =15 )
                self ._send (502 ,'BK 视频分片读取失败\n',head_only =head_only )
                return 

    @staticmethod
    def _build_vod_targets (u :str ,hdrs :dict |None ,alt_hosts :tuple )->list [tuple [str ,dict ]]:
        tp =urllib .parse .urlsplit (u )
        alts =[]
        for alt_s ,alt_n in (alt_hosts or ()):
            if (alt_s ,alt_n )!=(tp .scheme ,tp .netloc ):
                alts .append (urllib .parse .urlunsplit ((alt_s ,alt_n ,tp .path ,tp .query ,'')))
        hdrs_copy =dict (hdrs or {})
        pairs =[(u ,hdrs_copy )]+[(au ,hdrs_copy )for au in alts ]
        mult =2 if len (pairs )>=2 else 3
        return (pairs *mult )[:6 ]

    @staticmethod
    def _refresh_vod_seq (sess :dict ,ch ,seg_num :int ,failed_token_ts :float ,force_gap :bool =False )->tuple [str ,dict ,tuple ]:
        global _active_catchup_count
        with sess ['lock']:
            if (not force_gap )and sess ['token_ts']!=failed_token_ts and (time .monotonic ()-sess ['token_ts'])<15.0 :
                u =sess ['seg_overrides'].get (seg_num )or f"{sess ['prefix']}{seg_num }{sess ['suffix']}"
                return u ,dict (sess ['headers']),sess ['alt_hosts']
            now_wall =int (time .time ())
            est_ts =max (int (sess ['start_ts']),int (sess ['start_pdt']+(seg_num -sess ['start_seq'])*sess ['avg_dur']))
            est_ts =min (est_ts ,max (int (sess ['start_ts']),now_wall -10 ))
            pref =sess .get ('preferred_origin')
            with _active_catchup_lock :
                _active_catchup_count +=1
            try :
                if _resolve_bk_point is _ORIG_RESOLVE_BK_POINT :
                    res =_resolve_bk_point (ch ,est_ts ,validate_first =False ,preferred_origin =pref )
                else :
                    res =_resolve_bk_point (ch ,est_ts ,validate_first =False )
            finally :
                with _active_catchup_lock :
                    _active_catchup_count =max (0 ,_active_catchup_count -1 )
            sess ['headers']=dict (res ['headers'])
            sess ['alt_hosts']=res ['alt_hosts']
            sess ['token_ts']=res ['mono_ts']
            apply_pref =bool (pref and len (pref )==2 and pref in res ['alt_hosts'])
            matched =[]
            for e in res ['entries']:
                eu =_replace_url_origin (e ['url'],pref [0 ],pref [1 ])if apply_pref else e ['url']
                em =_BK_SEQ_SEG_RE .match (eu )
                if em :
                    matched .append ((int (em .group (2 )),em .group (1 ),em .group (3 ),eu ))
            if matched :
                for mseq ,mpfx ,msfx ,mu in matched :
                    if mseq ==seg_num :
                        sess ['prefix'],sess ['suffix']=mpfx ,msfx
                        sess ['seg_overrides'][seg_num ]=mu
                        return mu ,dict (sess ['headers']),sess ['alt_hosts']
                closest =min (matched ,key =lambda it :abs (it [0 ]-seg_num ))
                sess ['prefix'],sess ['suffix']=closest [1 ],closest [2 ]
                if force_gap :
                    sess ['seg_overrides'][seg_num ]=closest [3 ]
                    return closest [3 ],dict (sess ['headers']),sess ['alt_hosts']
                return f"{closest [1 ]}{seg_num }{closest [2 ]}",dict (sess ['headers']),sess ['alt_hosts']
            u =res ['entries'][0 ]['url']
            if apply_pref :
                u =_replace_url_origin (u ,pref [0 ],pref [1 ])
            if force_gap :
                sess ['seg_overrides'][seg_num ]=u
            return u ,dict (sess ['headers']),sess ['alt_hosts']

    @staticmethod
    def _resolve_vod_slot (sess :dict ,ch ,idx :int ,force :bool =False )->tuple [str ,dict ,tuple ]:
        global _active_catchup_count
        with sess ['lock']:
            item =sess ['slot_urls'].get (idx )
            now_mono =time .monotonic ()
            if (not force )and item and (now_mono -item [3 ])<240.0 :
                return item [0 ],dict (item [1 ]),item [2 ]
            now_wall =int (time .time ())
            target_ts =max (int (sess ['start_ts']),int (sess ['base_pdt']+idx *sess ['slot_dur']))
            target_ts =min (target_ts ,max (int (sess ['start_ts']),now_wall -10 ))
            pref =sess .get ('preferred_origin')
            with _active_catchup_lock :
                _active_catchup_count +=1
            try :
                if _resolve_bk_point is _ORIG_RESOLVE_BK_POINT :
                    res =_resolve_bk_point (ch ,target_ts ,validate_first =False ,preferred_origin =pref )
                else :
                    res =_resolve_bk_point (ch ,target_ts ,validate_first =False )
            finally :
                with _active_catchup_lock :
                    _active_catchup_count =max (0 ,_active_catchup_count -1 )
            base_pdt =float (sess ['base_pdt'])
            slot_dur =float (sess ['slot_dur'])
            total_slots =int (sess ['total_slots'])
            hdrs =dict (res ['headers'])
            alts =res ['alt_hosts']
            best_entry =None
            best_dist =float ('inf')
            for e_i ,e in enumerate (res ['entries']):
                epdt =e .get ('pdt')
                if epdt is not None :
                    s_idx =int (round ((epdt -base_pdt )/slot_dur ))
                    dist =abs (s_idx -idx )
                else :
                    s_idx =idx +e_i
                    dist =e_i
                if 0 <=s_idx <total_slots :
                    sess ['slot_urls'][s_idx ]=(e ['url'],hdrs ,alts ,res ['mono_ts'])
                if dist <best_dist :
                    best_dist =dist
                    best_entry =e ['url']
            if idx not in sess ['slot_urls']and best_entry :
                sess ['slot_urls'][idx ]=(best_entry ,hdrs ,alts ,res ['mono_ts'])
            chosen =sess ['slot_urls'][idx ]
            return chosen [0 ],dict (chosen [1 ]),chosen [2 ]

    def _send_bk_vod_segment (self ,slug :str ,sid :str ,seg_num :int ,head_only :bool ):
        global _last_catchup_at 
        _last_catchup_at =time .monotonic ()
        ch =CHANNEL_MAP .get (slug )
        with _bk_vod_lock :
            sess =_bk_vod_sessions .get (sid )
            now_mono =time .monotonic ()
            if sess and sess .get ('slug')==slug and (now_mono -sess .get ('last_access',0 ))<BK_VOD_SESSION_TTL :
                sess ['last_access']=now_mono
                _bk_vod_sessions .move_to_end (sid )
            else :
                if sess and (now_mono -sess .get ('last_access',0 ))>=BK_VOD_SESSION_TTL :
                    _bk_vod_sessions .pop (sid ,None )
                sess =None
        if not ch or not sess :
            self ._send (404 ,'回看会话已过期或不存在\n',head_only =head_only )
            return
        cache_key =f'bkvod:{slug }:{sid }:{seg_num }'
        range_header =self .headers .get ('Range')
        if not range_header and not head_only :
            cached_item =global_ts_cache .get (cache_key )
            if cached_item is not None :
                cached_bytes ,cached_headers =cached_item
                try :
                    self .send_response (200 )
                    has_cl =False
                    has_ar =False
                    for k ,v in cached_headers .items ():
                        kl =k .lower ()
                        if kl =='content-length':
                            has_cl =True
                        elif kl =='accept-ranges':
                            has_ar =True
                        self .send_header (k ,v )
                    if not has_cl :
                        self .send_header ('Content-Length',str (len (cached_bytes )))
                    if not has_ar :
                        self .send_header ('Accept-Ranges','bytes')
                    self .send_header ('X-Cache','HIT-RAM')
                    self .send_header ('Access-Control-Allow-Origin','*')
                    self .send_header ('Cache-Control','public, max-age=300')
                    self .end_headers ()
                    self .wfile .write (cached_bytes )
                    return
                except ConnectionError :
                    return
        method ='HEAD'if head_only else 'GET'
        token_ts_snap =0.0
        try :
            if sess ['mode']=='seq':
                with sess ['lock']:
                    token_ts_snap =float (sess ['token_ts'])
                    primary_u =sess ['seg_overrides'].get (seg_num )or f"{sess ['prefix']}{seg_num }{sess ['suffix']}"
                    hdrs =dict (sess ['headers'])
                    alts =sess ['alt_hosts']
                if (time .monotonic ()-token_ts_snap )>=240.0 :
                    try :
                        primary_u ,hdrs ,alts =self ._refresh_vod_seq (sess ,ch ,seg_num ,token_ts_snap ,force_gap =False )
                        with sess ['lock']:
                            token_ts_snap =float (sess ['token_ts'])
                    except Exception as pre_exc :
                        if _is_bk_copyright_error (str (pre_exc )):
                            raise
            else :
                primary_u ,hdrs ,alts =self ._resolve_vod_slot (sess ,ch ,seg_num ,force =False )
                pref =sess .get ('preferred_origin')
                if pref and len (pref )==2 and pref in alts :
                    primary_u =_replace_url_origin (primary_u ,pref [0 ],pref [1 ])
        except Exception as exc :
            err_msg =str (exc )
            code =403 if _is_bk_copyright_error (err_msg )else 502
            self ._send (code ,f'BK 回看分片解析失败: {err_msg }\n',head_only =head_only )
            return

        last_code =502
        last_err ='BK 回看分片读取失败'
        for outer in range (2 ):
            targets =sorted (self ._build_vod_targets (primary_u ,hdrs ,alts ),key =lambda item :1 if _bk_is_host_penalized (urllib .parse .urlsplit (item [0 ])[:2 ])else 0 )
            unique_hosts =max (1 ,len ({urllib .parse .urlsplit (tu )[:2 ]for tu ,_ in targets }))
            seen_403_hosts =set ()
            need_gap =False
            can_refresh =False
            saw_incomplete =False
            for att ,(tu ,th )in enumerate (targets ):
                if att >0 and _is_socket_closed (self .connection ):
                    return
                try :
                    vod_timeout =2.5 if head_only else (3.5 if (att ==0 and unique_hosts >1 )else (6.5 if att <len (targets )-1 else 10.0 ))
                    if att >=unique_hosts and saw_incomplete and not range_header and not head_only and _bk_http_open is _ORIG_BK_HTTP_OPEN :
                        status ,resp_headers ,_fu ,data =_bk_fetch_ts_via_ranges (tu ,th ,timeout =5.0 )
                    else :
                        status ,resp_headers ,_fu ,data =_bk_http_open (tu ,th ,'*/*',method ,timeout =vod_timeout ,range_header =range_header )
                    pass_headers ={}
                    for k ,v in resp_headers .items ():
                        if k .lower ()in ('content-type','content-range','accept-ranges','content-length'):
                            pass_headers [k ]=v
                    if head_only :
                        pass_headers .setdefault ('Accept-Ranges','bytes')
                        self ._send (status ,b'',resp_headers .get ('Content-Type','video/mp2t'),head_only =True ,extra_headers =pass_headers )
                        return
                    ctype =(resp_headers .get ('Content-Type')or '').lower ()
                    too_short_vod =(_bk_http_open is _ORIG_BK_HTTP_OPEN and bk_playurls is _ORIG_BK_PLAYURLS and urllib .request .urlopen is _ORIG_URLOPEN and status ==200 and not range_header and len (data )<32768 )
                    if not data or too_short_vod or status not in (200 ,206 )or ctype .startswith ('text/html')or (status ==200 and not range_header and data [0 ]!=0x47 ):
                        if too_short_vod :
                            _bk_mark_host_slow (tu )
                            saw_incomplete =True
                        last_code =502
                        last_err ='BK 回看分片内容无效'
                        can_refresh =True
                        continue
                    _bk_clear_host_slow (tu )
                    win_origin =urllib .parse .urlsplit (tu )[:2 ]
                    if win_origin !=urllib .parse .urlsplit (primary_u )[:2 ]and win_origin [0 ]=='https'and win_origin [1 ]:
                        with sess ['lock']:
                            sess ['preferred_origin']=win_origin
                            if sess ['mode']=='seq'and sess .get ('prefix'):
                                sess ['prefix']=_replace_url_origin (sess ['prefix'],win_origin [0 ],win_origin [1 ])
                    out_headers ={k :v for k ,v in pass_headers .items ()if k .lower ()!='content-length'}
                    out_headers .setdefault ('Content-Type','video/mp2t')
                    out_headers .setdefault ('Accept-Ranges','bytes')
                    out_headers ['Content-Length']=str (len (data ))
                    if status ==200 and not range_header :
                        global_ts_cache .set (cache_key ,data ,out_headers )
                    try :
                        self .send_response (status )
                        for k ,v in out_headers .items ():
                            self .send_header (k ,v )
                        self .send_header ('X-Cache','MISS-UPSTREAM')
                        self .send_header ('Access-Control-Allow-Origin','*')
                        self .send_header ('Cache-Control','public, max-age=300')
                        self .end_headers ()
                        self .wfile .write (data )
                    except ConnectionError :
                        pass
                    return
                except urllib .error .HTTPError as exc :
                    with exc :
                        try :
                            exc .read ()
                        except Exception :
                            pass
                        last_code =exc .code
                        last_err =f'BK 回看分片 HTTP {exc .code }'
                        if exc .code in (404 ,410 ):
                            need_gap =True
                            can_refresh =True
                            break
                        if exc .code ==403 and not _bk_retry_after_long (exc ):
                            can_refresh =True
                            seen_403_hosts .add (urllib .parse .urlsplit (tu )[:2 ])
                            if len (seen_403_hosts )>=unique_hosts :
                                break
                            if att <len (targets )-1 :
                                time .sleep (0.1 )
                                continue
                        if exc .code in (429 ,500 ,502 ,503 ,504 )and not _bk_retry_after_long (exc ):
                            can_refresh =True
                            if att <len (targets )-1 :
                                time .sleep (0.15 )
                                continue
                        else :
                            break
                except (http .client .HTTPException ,OSError )as exc :
                    _bk_mark_host_slow (tu )
                    if isinstance (exc ,http .client .IncompleteRead ):
                        saw_incomplete =True
                    last_code =502
                    last_err =f'BK 回看分片读取失败: {type (exc ).__name__ }'
                    can_refresh =True
                    if att <len (targets )-1 :
                        time .sleep (0.15 )
            if outer ==0 and can_refresh :
                if _is_socket_closed (self .connection ):
                    return
                try :
                    if sess ['mode']=='seq':
                        primary_u ,hdrs ,alts =self ._refresh_vod_seq (sess ,ch ,seg_num ,token_ts_snap ,force_gap =need_gap )
                    else :
                        primary_u ,hdrs ,alts =self ._resolve_vod_slot (sess ,ch ,seg_num ,force =True )
                    continue
                except Exception as exc :
                    err_msg =str (exc )
                    if _is_bk_copyright_error (err_msg ):
                        self ._send (403 ,f'[{slug }] 版权限制无法回看: {err_msg }\n',head_only =head_only )
                        return
                    break
            break
        self ._send (last_code ,f'{last_err }\n',head_only =head_only )

    def _try_device_playlist (self ,canonical :str ,ch ,host :str ,proto :str ,head_only :bool ,bypass_debounce :bool =False )->bool :
        global _device_transport_fails ,_device_transport_cooldown_until 
        if canonical not in active_backend_channels or not resolver_ready ()or resolver is None :
            return False 
        if isinstance (resolver ,Resolver )and time .monotonic ()<_device_transport_cooldown_until :
            return False 
        if resolver .is_channel_in_cooldown (canonical ):
            return False 
        if bypass_debounce and isinstance (resolver ,Resolver ):
            with resolver .state_lock :
                resolver .state .zap_generations [canonical ]=resolver .state .zap_generations .get (canonical ,0 )+1 
                resolver .state .zap_pending_channels .discard (canonical )
                if resolver .state .zap_pending ==canonical :
                    resolver .state .zap_pending =''
        prev_fail =resolver .get_channel_failure_info (canonical )
        try :
            pl =resolver .fetch_channel_playlist (canonical ,host ,proto ,bypass_debounce =bypass_debounce )
            if pl and '#EXTM3U'in pl and ('#EXTINF:'in pl or '#EXT-X-STREAM-INF:'in pl ):
                if isinstance (resolver ,Resolver ):
                    _device_transport_fails =0 
                    _device_transport_cooldown_until =0.0 
                self .send_live_playlist (ch ,'device',pl ,head_only )
                return True 
        except Exception as e :
            err_low =str (e ).lower ()
            if isinstance (resolver ,Resolver ):
                if any ((tok in err_low for tok in ('connection refused','timed out','network is unreachable','name or service not known','upstream segment','upstream m3u8'))):
                    _device_transport_fails +=1 
                    if _device_transport_fails >=2 :
                        _device_transport_cooldown_until =time .monotonic ()+120.0 
                else :
                    _device_transport_fails =0 
            with resolver .state_lock :
                resolver .state .cache .pop (canonical ,None )
                resolver .state .playlist_cache .pop (canonical ,None )
                cur_fail =resolver .state .channel_failures .get (canonical )
                if cur_fail is None or cur_fail ==prev_fail :
                    fail_cnt =(cur_fail [2 ]+1 )if cur_fail else 1 
                    resolver .state .channel_failures [canonical ]=(now_f64 (),str (e ),fail_cnt )
            fail_info =resolver .get_channel_failure_info (canonical )if resolver else None 
            fail_cnt =fail_info [2 ]if fail_info else 1 
            if fail_cnt <=1 :
                cd_sec =15 
            elif fail_cnt ==2 :
                cd_sec =60 
            else :
                cd_sec =120 
            clean_err =str (e ).strip ()
            log (f'[{canonical }] 高码率播放暂时受限 ({clean_err })，平滑回退 1080p (冷却 {cd_sec }s)',min_interval =5.0 )
        return False 

    def do_GET (self ,head_only =False ):
        parts =urllib .parse .urlsplit (self .path )
        path =parts .path 
        m_bk_vod =re .fullmatch (r'/bk-vod/([\w-]+)/([a-f0-9]{16})/(\d+)\.ts',path )
        if m_bk_vod :
            self ._send_bk_vod_segment (m_bk_vod .group (1 ),m_bk_vod .group (2 ),int (m_bk_vod .group (3 )),head_only )
            return 
        m_bk =re .fullmatch (r'/bk/([\w-]+)/([a-f0-9]{64})\.ts',path )
        if m_bk :
            self ._send_bk_segment (*m_bk .groups (),head_only )
            return 
        catchup_times =parse_catchup_query (parts .query )
        if path in ('/','/index.html'):
            host =header_value_clean (self .headers .get ('Host',f'localhost:{server_port }')).strip ()or f'localhost:{server_port }'
            text =(
            f"====================================================\n"
            f"ysp-live IPTV 直播网关运行中 (端口: {server_port })\n"
            f"📢 官方发布社区: {AUTHOR_COMMUNITY}\n"
            f"📢 官方发布频道: {AUTHOR_CHANNEL}\n"
            f"⚠️ 严正声明: 其他任何渠道均非作者发布！\n"
            f"====================================================\n\n"
            f"全频道订阅: http://{host }/all.m3u\n"
            f"系统健康度: http://{host }/health\n"
            f"实时诊断日志: http://{host }/diag\n"
            )
            self ._send (200 ,text ,'text/plain; charset=utf-8',head_only =head_only )
            return 
        if path =='/favicon.ico':
            fav ='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y=".9em" font-size="90">📺</text></svg>'
            self ._send (200 ,fav ,'image/svg+xml',head_only =head_only )
            return 
        if path =='/health':
            now =time .time ()
            if resolver :
                lock =getattr (resolver ,'state_lock',None )
                cm =lock if hasattr (lock ,'__enter__')else contextlib .nullcontext ()
                with cm :
                    sess =resolver .state .app_session 
                    sessions_snap =list (resolver .state .sessions .values ())
            else :
                sess =None 
                sessions_snap =[]
            engine_ready =resolver_ready ()
            cache_info =global_ts_cache .stats ()
            active_slots =len ([s for s in sessions_snap if s and resolver .app_session_fresh (s )])
            health_data ={
            "ok":True ,
            "version":__version__ ,
            "author_community":AUTHOR_COMMUNITY ,
            "author_channel":AUTHOR_CHANNEL ,
            "notice":"其他渠道均非作者发布！",
            "uptime_sec":int (now -server_start_time ),
            "engine":{
            "ready":engine_ready ,
            "active_device_slots":active_slots ,
            "session_valid":bool (sess and resolver and resolver .app_session_fresh (sess )),
            "heartbeat_count":sess .heartbeat_count if sess else 0 ,
            "guid":sess .cloud_guid if sess else ""
            },
            "channels":len (global_channel_dir .unique_channels ()),
            "ts_cache":cache_info ,
            "routes":["/","/all.m3u","/diag","/health","/<channel>.m3u8","/proxy.ts"]
            }
            self ._send (200 ,json .dumps (health_data ,ensure_ascii =False ,indent =2 ),'application/json; charset=utf-8',head_only =head_only )
            return 
        if path =='/all.m3u':
            host =header_value_clean (self .headers .get ('Host',f'localhost:{server_port }')).strip ()or f'localhost:{server_port }'
            raw_proto =self .headers .get ('X-Forwarded-Proto','http').split (',')[0 ].strip ().lower ()
            proto =raw_proto if raw_proto in ('http','https')else 'http'
            qs =urllib .parse .parse_qs (parts .query )
            target_group =qs .get ('group',[None ])[0 ]
            k4_val =qs .get ('k4',['0'])[0 ].lower ()
            only_4k =k4_val in ('1','true','yes')
            lines =[
            '#EXTM3U url-tvg="https://epg.zsdc.eu.org/t.xml.gz,https://epg.pw/xmltv/epg_CN.xml.gz" x-tvg-url="https://epg.zsdc.eu.org/t.xml.gz"',
            '#EXT-X-APTV-PREVIEW: FALSE',
            '#EXT-X-APTV-LATENCY: FALSE',
            '#EXT-X-APTV-LOGO: FALSE'
            ]
            for ch_meta in global_channel_dir .unique_channels ():
                slug =ch_meta ['slug']
                name =ch_meta ['name']
                grp =ch_meta ['group']
                logo =ch_meta ['logo']
                tid =ch_meta ['tvg_id']
                if target_group and target_group not in grp :
                    continue 
                if only_4k and (slug not in TRUE_4K_CHANNELS ):
                    continue 
                attrs =f' tvg-id="{tid }" tvg-name="{name }" tvg-logo="{logo }" group-title="{grp }"'
                if slug in TIMESHIFT_SUPPORTED :
                    attrs +=' catchup="append" catchup-days="7" catchup-source="?playseek=${(b)yyyyMMddHHmmss}-${(e)yyyyMMddHHmmss}"'
                lines .append (f'#EXTINF:-1{attrs },{name }')
                lines .append (f'{proto }://{host }/{slug }.m3u8')
            self ._send (200 ,'\n'.join (lines )+'\n','application/vnd.apple.mpegurl',head_only =head_only )
            return 
        if path =='/diag':
            info =[]
            now =time .time ()
            info .append ("====================================================")
            info .append (f"ysp-live {__version__} 诊断报告 (运行时间: {int (now -server_start_time )}s)")
            info .append ("📢 首发地址")
            info .append (f"社区：Gary's Club ({AUTHOR_COMMUNITY})")
            info .append (f"频道：Gary's Club Channel ({AUTHOR_CHANNEL})")
            info .append ("⚠️ 其他任何分发渠道均非作者本人！")
            info .append ("====================================================")
            engine_status ='就绪'if resolver_ready ()else '未就绪(1080p自动回退)'
            if resolver :
                lock =getattr (resolver ,'state_lock',None )
                cm =lock if hasattr (lock ,'__enter__')else contextlib .nullcontext ()
                with cm :
                    s0 =resolver .state .sessions .get (0 )
            else :
                s0 =None 
            if s0 and resolver :
                resolver .evict_idle_links (s0 ,LINK_IDLE_TIMEOUT )
            links_limit_cfg =getattr (resolver .args ,'links_per_device',6 )if resolver else 6 
            pool_ch_count =len (active_backend_channels )
            info .append (f"单设备并发池状态: {engine_status }")
            s0_linked =len (s0 .linked_channels )if s0 else 0 
            s0_fresh =bool (s0 and resolver and resolver .app_session_fresh (s0 ))
            s0_hb =s0 .heartbeat_count if s0 else 0 
            s0_guid =s0 .cloud_guid if s0 else '无'
            s0_hb_err =s0 .last_heartbeat_error if s0 else ''
            info .append (f"高码率设备状态 ({pool_ch_count } 路共用): {('有效'if s0_fresh else '未就绪')}, 占用={s0_linked }/{links_limit_cfg }, 心跳={s0_hb }, GUID={s0_guid }")
            if s0_hb_err :
                info .append (f'Slot 0 心跳日志: {s0_hb_err }')
            c_stats =global_ts_cache .stats ()
            info .append (f"分片内存缓存: 条目={c_stats ['count']}, 占用={c_stats ['size_mb']}MB, 命中率={c_stats ['hit_rate']} (命中:{c_stats ['hits']}/未中:{c_stats ['misses']})")
            info .append ('--- 频道状态列表 ---')
            for ch_meta in global_channel_dir .unique_channels ():
                slug =ch_meta ['slug']
                ch =CHANNEL_MAP .get (slug )
                age ='%ds前'%int (now -ch .last_ok )if ch and ch .last_ok else '从未拉取'
                source = ch.timeline.source if ch else None
                mode_str = '4K/高码率' if source == 'device' else (source or (ch.mode if ch and ch.last_ok else 'idle'))
                cooldown_str =''
                if resolver and resolver .is_channel_in_cooldown (slug ):
                    fail_info =resolver .get_channel_failure_info (slug )
                    if fail_info :
                        cd =15.0 if fail_info [2 ]<=1 else (60.0 if fail_info [2 ]==2 else 120.0 )
                        rem_sec =max (0 ,int (cd -(now -fail_info [0 ])))
                        cooldown_str =f' [高码冷却剩{rem_sec }s]'
                err_msg =ch .last_error if ch else '无'
                info .append (f"{slug } ({ch_meta ['name']}) 模式={mode_str }{cooldown_str } 上次刷新={age } 错误={err_msg or '无'}")
            if global_log_ring :
                info .append ('--- 最近运行事件 (最新 30 条) ---')
                clean_logs = [re.sub(r'\033\[[0-9;]*m', '', line) for line in list(global_log_ring)[-30:]]
                info .extend (clean_logs)
            self ._send (200 ,'\n'.join (info )+'\n',head_only =head_only )
            return 
        if path in ('/proxy.ts','/proxy'):
            token =proxy_ts_token (self .path )
            if not token :
                self ._send (400 ,'missing proxy ts token\n',head_only =head_only )
                return 
            try :
                real_url =decode_proxy_ts_url (token )
            except YsptpError as err :
                self ._send (400 ,f'{err }\n',head_only =head_only )
                return 
            if not _is_allowed_ts_proxy_url (real_url ,resolver ):
                self ._send (403 ,'forbidden proxy ts url\n',head_only =head_only )
                return 
            range_header =self .headers .get ('Range')
            cached_item =global_ts_cache .get (real_url )
            if cached_item is not None :
                cached_bytes ,cached_headers =cached_item 
                total_len =len (cached_bytes )
                rm =re .match (r'^bytes=(\d+)-(\d*)$',range_header .strip ())if range_header else None 
                if not range_header :
                    try :
                        self .send_response (200 )
                        has_cl =False 
                        for k ,v in cached_headers .items ():
                            if k .lower ()=='content-length':
                                has_cl =True 
                            self .send_header (k ,v )
                        if not has_cl :
                            self .send_header ('Content-Length',str (total_len ))
                        self .send_header ('X-Cache','HIT-RAM')
                        self .send_header ('Access-Control-Allow-Origin','*')
                        self .send_header ('Cache-Control','public, max-age=300')
                        self .end_headers ()
                        if not head_only :
                            self .wfile .write (cached_bytes )
                        return 
                    except ConnectionError :
                        return 
                elif rm and total_len >0 :
                    s_idx =int (rm .group (1 ))
                    e_idx =int (rm .group (2 ))if rm .group (2 )else (total_len -1 )
                    e_idx =min (e_idx ,total_len -1 )
                    if 0 <=s_idx <=e_idx :
                        slice_bytes =cached_bytes [s_idx :e_idx +1 ]
                        try :
                            self .send_response (206 )
                            self .send_header ('Content-Type',cached_headers .get ('Content-Type','video/mp2t'))
                            self .send_header ('Accept-Ranges','bytes')
                            self .send_header ('Content-Range',f'bytes {s_idx }-{e_idx }/{total_len }')
                            self .send_header ('Content-Length',str (len (slice_bytes )))
                            self .send_header ('X-Cache','HIT-RAM')
                            self .send_header ('Access-Control-Allow-Origin','*')
                            self .send_header ('Cache-Control','public, max-age=300')
                            self .end_headers ()
                            if not head_only :
                                self .wfile .write (slice_bytes )
                            return 
                        except ConnectionError :
                            return 
            try :
                playback_headers =resolver .playback_headers_for_ts_url (real_url )if resolver else {}
            except YsptpError as err :
                self ._send (500 ,f'{err }\n',head_only =head_only )
                return 
            headers_sent =False 
            try :
                extra ={"Range":header_value_clean (range_header )}if range_header else {}
                base_headers =_playback_request_headers (playback_headers ,extra )
                orig_origin =urllib .parse .urlsplit (real_url )[:2 ]
                req_method ="GET"
                resp =None 
                for proxy_try in range (2 ):
                    current_url =real_url 
                    resp =None 
                    try :
                        for _hop in range (4 ):
                            cur_parts =urllib .parse .urlsplit (current_url )
                            cur_host =(cur_parts .hostname or '').lower ()
                            if cur_parts [:2 ]==orig_origin or live_playback_host_needs_signed_headers (cur_host ):
                                req_headers =base_headers 
                            else :
                                req_headers ={k :v for k ,v in base_headers .items ()if k in ('Accept','Accept-Encoding','Connection','User-Agent','Range')}
                            resp =open_media (current_url ,req_headers ,method =req_method ,timeout =10 if head_only else 15 )
                            loc =resp .headers .get ('Location')if resp .status in (301 ,302 ,303 ,307 ,308 )else None 
                            if loc :
                                resp .close ()
                                next_url =urllib .parse .urljoin (current_url ,loc )
                                if not (_is_allowed_ts_proxy_url (next_url ,resolver )or _is_safe_public_redirect_target (next_url )):
                                    self ._send (403 ,'forbidden redirect target\n',head_only =head_only )
                                    return 
                                current_url =next_url 
                                resp =None 
                                continue 
                            break 
                        if resp is not None and resp .status in (500 ,502 ,503 ,504 )and proxy_try ==0 :
                            resp .close ()
                            time .sleep (0.15 )
                            continue 
                        break 
                    except (OSError ,http .client .HTTPException ):
                        if proxy_try ==0 :
                            time .sleep (0.15 )
                            continue 
                        raise 
                if resp is None :
                    self ._send (502 ,'too many redirects\n',head_only =head_only )
                    return 
                with resp :
                    if resp .status in (401 ,403 ,404 ,410 )and resolver is not None :
                        resolver .invalidate_ts_url (real_url )
                    resp_headers_to_pass ={}
                    for k ,v in resp .headers .items ():
                        kl =k .lower ()
                        if kl in ('content-type','content-range','accept-ranges','content-length'):
                            resp_headers_to_pass [k ]=v 
                    if head_only and resp .status ==200 and not range_header :
                        head_buf =bytearray ()
                        head_over =False 
                        while True :
                            chunk =resp .read (262144 )
                            if not chunk :
                                break 
                            if len (head_buf )+len (chunk )<=35 *1024 *1024 :
                                head_buf .extend (chunk )
                            else :
                                head_over =True 
                                head_buf .clear ()
                                break 
                        if not head_over and head_buf :
                            for hk in list (resp_headers_to_pass .keys ()):
                                if hk .lower ()=='content-length':
                                    resp_headers_to_pass .pop (hk ,None )
                            resp_headers_to_pass ['Content-Length']=str (len (head_buf ))
                            global_ts_cache .set (real_url ,bytes (head_buf ),resp_headers_to_pass )
                    headers_sent =True 
                    self .send_response (resp .status )
                    for k ,v in resp_headers_to_pass .items ():
                        self .send_header (k ,v )
                    self .send_header ('X-Cache','MISS-UPSTREAM')
                    self .send_header ('Access-Control-Allow-Origin','*')
                    self .send_header ('Cache-Control','public, max-age=300')
                    self .end_headers ()
                    if not head_only :
                        body_buffer =bytearray ()
                        is_oversized =False 
                        expected_len =None 
                        cl_val =resp_headers_to_pass .get ('Content-Length')or resp_headers_to_pass .get ('content-length')
                        if cl_val :
                            try :
                                expected_len =int (cl_val )
                                if expected_len >35 *1024 *1024 :
                                    is_oversized =True 
                            except ValueError :
                                pass 
                        while True :
                            chunk =resp .read (262144 )
                            if not chunk :
                                break 
                            self .wfile .write (chunk )
                            if resp .status ==200 and not is_oversized :
                                if len (body_buffer )+len (chunk )<=35 *1024 *1024 :
                                    body_buffer .extend (chunk )
                                else :
                                    is_oversized =True 
                                    body_buffer .clear ()
                        if resp .status ==200 and not is_oversized and body_buffer :
                            if expected_len is None or len (body_buffer )==expected_len :
                                global_ts_cache .set (real_url ,bytes (body_buffer ),resp_headers_to_pass )
            except ConnectionError :
                pass 
            except Exception as e :
                if resolver is not None :
                    resolver .invalidate_ts_url (real_url )
                if not headers_sent :
                    try :
                        self .send_error (502 ,f'Upstream CDN error: {e }')
                    except Exception :
                        pass 
            return 
        if path =='/engine_proxy':
            qs =urllib .parse .parse_qs (parts .query )
            target =qs .get ('url',[''])[0 ]
            if not target :
                self ._send (400 ,'missing url\n',head_only =head_only )
                return 
            if not _is_safe_engine_proxy_url (target ):
                self ._send (403 ,'forbidden url\n',head_only =head_only )
                return 
            if not head_only :
                cached_item =global_ts_cache .get (target )
                if cached_item is not None :
                    cached_bytes ,cached_headers =cached_item 
                    self ._send (200 ,cached_bytes ,cached_headers .get ('Content-Type','video/mp2t'),head_only =False )
                    return 
            opener =loopback_opener .open if urllib .parse .urlsplit (target ).hostname in ('127.0.0.1','localhost')else urllib .request .urlopen 
            for attempt in range (2 ):
                try :
                    req =urllib .request .Request (target ,headers ={'User-Agent':UA ,'Accept':'*/*'},method ='HEAD'if head_only else 'GET')
                    with opener (req ,timeout =10.0 )as resp :
                        ctype =resp .headers .get ('Content-Type','video/mp2t')
                        if head_only :
                            extra_h ={}
                            cl =resp .headers .get ('Content-Length')
                            if cl :
                                extra_h ['Content-Length']=cl 
                            self ._send (resp .status ,b'',ctype ,head_only =True ,extra_headers =extra_h )
                            return 
                        data =resp .read (35 *1024 *1024 +1 )
                        if len (data )>35 *1024 *1024 :
                            self ._send (502 ,'upstream segment too large\n',head_only =head_only )
                            return 
                        if resp .status ==200 and data :
                            global_ts_cache .set (target ,data ,{'Content-Type':ctype ,'Content-Length':str (len (data ))})
                        self ._send (resp .status ,data ,ctype ,head_only =head_only )
                        return 
                except (http .client .HTTPException ,OSError )as e :
                    if attempt ==0 :
                        time .sleep (0.2 )
                        continue 
                    self ._send (502 ,f'engine proxy error: {e }\n',head_only =head_only )
                    return 
                except Exception as e :
                    self ._send (502 ,f'engine proxy error: {e }\n',head_only =head_only )
                    return 
        m =re .match (r'^/([\w-]+)\.m3u8$',path )
        if m :
            global _latest_live_slug ,_last_catchup_at 
            self.live_request_started = next(_live_request_seq)
            raw_slug =normalize_channel (m .group (1 ))
            canonical =ALIAS_MAP .get (raw_slug ,raw_slug )
            ch =get_channel_instance (canonical )
            if not ch :
                self ._send (404 ,'未知频道\n',head_only =head_only )
                return 
            host =header_value_clean (self .headers .get ('Host',f'localhost:{server_port }')).strip ()or f'localhost:{server_port }'
            proto =self .headers .get ('X-Forwarded-Proto','http').split (',')[0 ].strip ().lower ()or 'http'
            if catchup_times and (canonical in TIMESHIFT_SUPPORTED ):
                _latest_live_slug ='__catchup__'
                _last_catchup_at =time .monotonic ()
                if resolver is not None and isinstance (getattr (resolver ,'state',None ),ResolverState ):
                    z_lock =getattr (resolver ,'state_lock',None )
                    if z_lock is not None and hasattr (z_lock ,'__enter__'):
                        with z_lock :
                            resolver .state .zap_channel =''
                start_ts ,end_ts =catchup_times 
                try :
                    pl =fetch_bk_catchup_playlist (ch ,start_ts ,end_ts ,origin =f'{proto }://{host }')
                    self ._send (200 ,pl ,'application/vnd.apple.mpegurl',head_only =head_only ,extra_headers ={'X-YSP-Source':'bk-catchup'})
                    return 
                except Exception as e :
                    err_msg =str (e )
                    status_code =403 if _is_bk_copyright_error (err_msg )else 503
                    label ='版权限制无法回看'if status_code ==403 else '回看暂不可用'
                    self ._send (status_code ,f'[{canonical }] {label }: {err_msg }\n',head_only =head_only )
                    return
            _latest_live_slug =canonical 
            if self ._try_device_playlist (canonical ,ch ,host ,proto ,head_only ,bypass_debounce =False ):
                return 
            engine_tried =False 
            if _is_engine_available ():
                engine_tried =True 
                upstream_pl =fetch_upstream_engine_playlist (canonical ,host ,proto )
                if upstream_pl and '#EXTM3U'in upstream_pl and '#EXTINF:'in upstream_pl :
                    self .send_live_playlist (ch ,'engine',upstream_pl ,head_only )
                    return 
            now_ts =time .time ()
            ch .last_access =now_ts 
            with ch .lock :
                cached_pl =ch .last_built_playlist 
                cached_source = ch.last_built_source
                cached_age =now_ts -ch .last_built_time 
            max_cached_age =4.5 if cached_source =='bk'else 15.0
            bg_refresh_age =2.5 if cached_source =='bk'else 6.0
            if cached_pl and cached_age <max_cached_age and ('#EXTM3U'in cached_pl ):
                self.send_live_playlist(ch, cached_source, cached_pl, head_only, cached=True)
                if cached_age >bg_refresh_age :
                    trigger_background_refresh (ch )
                return 
            ch .register_client (self .connection )
            try :
                ensure_channel (ch )
                if cached_pl and cached_source =='bk'and (time .time ()-ch .last_ok )>=max_cached_age :
                    coalesce_refresh (ch .slug ,lambda :refresh_once (ch ,is_foreground =True ),timeout =8.0 )
            finally :
                ch .unregister_client (self .connection )
            pl =build_playlist (ch ,holdback =True )
            if pl and '#EXTM3U'in pl :
                with ch.lock:
                    source, pl = ch.last_built_source, ch.last_built_playlist
                self.send_live_playlist(ch, source, pl, head_only)
                return 
            if _is_socket_closed (self .connection ):
                return
            if not engine_tried and _is_engine_available ():
                upstream_pl =fetch_upstream_engine_playlist (canonical ,host ,proto )
                if upstream_pl and '#EXTM3U'in upstream_pl :
                    self .send_live_playlist (ch ,'engine',upstream_pl ,head_only )
                    return 
            if self ._try_device_playlist (canonical ,ch ,host ,proto ,head_only ,bypass_debounce =True ):
                return 
            if ch .last_error and not _is_bk_copyright_error (ch .last_error )and bk_playurls is _ORIG_BK_PLAYURLS and bk_refresh is _ORIG_BK_REFRESH :
                try :
                    if bk_refresh (ch ,is_foreground =True ,force_timeshift_live =True ):
                        ch .last_ok =time .time ()
                        with ch .lock :
                            t_dead =ch .thread is None or not ch .thread .is_alive ()
                        if t_dead :
                            ch .thread =threading .Thread (target =refresh_loop ,args =(ch ,),daemon =True )
                            ch .thread .start ()
                        ts_pl =build_playlist (ch ,holdback =True )
                        if ts_pl and '#EXTM3U'in ts_pl :
                            self .send_live_playlist (ch ,'bk',ts_pl ,head_only )
                            return 
                except Exception as ts_exc :
                    ch .last_error =('%s: %s'%(type (ts_exc ).__name__ ,ts_exc ))[:120 ]
            self ._send (503 ,'频道 %s 暂无数据 (%s), 请稍后重试\n'%(ch .name ,ch .last_error or '拉取中'),head_only =head_only )
            return 
        self ._send (404 ,'not found\n',head_only =head_only )
def init_resolver ():
    if resolver is None :
        return 
    log ('[系统] 正在初始化设备协议并发池…')
    retry_count =0 
    while True :
        try :
            resolver .ensure_slot_session (0 )
            set_resolver_ready (True )
            log (f'[系统] 设备身份就绪，高码率并发池已激活 (全部 {len (active_backend_channels )} 路按需解析)')
            break 
        except Exception as e :
            retry_count +=1 
            log (f'[系统] 设备协议初始化第 {retry_count } 次重试中: {e }，4K/高码率频道暂走 1080p 回退',min_interval =10.0 )
            set_resolver_ready (False )
            if 'HTTP 400'in str (e ):
                resolver .rotate_device_on_400 ('init:'+str (e )[:60 ])
            backoff =min (15.0 * (1.5 ** min (retry_count - 1 ,4 )),60.0 )
            time .sleep (backoff )
companion_proc =None 
def is_port_listening (port :int ,host :str ='127.0.0.1')->bool :
    try :
        with socket .socket (socket .AF_INET ,socket .SOCK_STREAM )as s :
            s .settimeout (0.5 )
            return s .connect_ex ((host ,port ))==0 
    except Exception :
        return False 
def start_companion_engine (script_dir :str ,port :int =8787 ):
    global companion_proc ,_engine_probe_state 
    if is_port_listening (port ):
        _engine_probe_state =(True ,time .monotonic ())
        log (f'[引擎] Web WASM 引擎已就绪: 端口 {port } 已处于运行状态')
        return 
    candidates =[
        os .path .join (script_dir ,'ysp-engine.js'),
        os .path .join (os .getcwd (),'ysp-engine.js'),
        '/app/ysp-engine.js'
    ]
    engine_file =None 
    for p in candidates :
        if os .path .isfile (p ):
            engine_file =p 
            break 
    if not engine_file :
        log ('[引擎] 未找到 ysp-engine.js，Web WASM 伴生引擎未启用')
        return 
    node_bin =shutil .which ('node')
    if not node_bin and os .name =='nt':
        win_node =os .path .join (os .environ .get ('ProgramFiles',r'C:\Program Files'),'nodejs','node.exe')
        if os .path .isfile (win_node ):
            node_bin =win_node 
    if not node_bin :
        log ('[引擎] 未检测到 node 可执行程序，Web WASM 伴生引擎未启用 (走设备协议/1080p 回退)')
        return 
    try :
        subp =__import__ ('subprocess')
        env =dict (os .environ )
        env ['YSP_GATEWAY_PORT']=str (server_port )
        env ['YSP_CATCHUP_CHANNELS']=','.join (sorted (TIMESHIFT_SUPPORTED ))
        companion_proc =subp .Popen (
            [node_bin ,engine_file ,str (port )],
            stdout =subp .DEVNULL ,
            stderr =subp .DEVNULL ,
            env =env ,
        )
        for _ in range (30 ):
            if is_port_listening (port ):
                _engine_probe_state =(True ,time .monotonic ())
                log (f'[引擎] Web WASM 伴生引擎 (Node.js) 自动启动成功: 端口 {port }')
                return 
            time .sleep (0.1 )
        if companion_proc .poll ()is not None :
            log ('[引擎] 警告: Web WASM 伴生引擎启动异常退出')
            companion_proc =None 
        else :
            log (f'[引擎] Web WASM 伴生引擎已在后台启动 (端口 {port })')
    except Exception as e :
        log (f'[引擎] Web WASM 伴生引擎启动失败: {e }')
        companion_proc =None 
def stop_companion_engine ():
    global companion_proc 
    if companion_proc is not None :
        p =companion_proc 
        companion_proc =None 
        try :
            if p .poll ()is None :
                p .terminate ()
                try :
                    p .wait (timeout =2.0 )
                except Exception :
                    p .kill ()
            log ('[引擎] Web WASM 伴生引擎 (Node.js) 已停止')
        except Exception :
            pass 
atexit .register (stop_companion_engine )
def _handle_sigterm (signum ,frame ):
    stop_companion_engine ()
    sys .exit (0 )
try :
    signal .signal (signal .SIGTERM ,_handle_sigterm )
except Exception :
    pass 
def main ():
    global resolver ,server_port ,engine_port ,global_channel_dir ,global_ts_cache ,_engine_disabled 
    if os.name == 'nt':
        os.system('') 
    ap =argparse .ArgumentParser (description =f'央视频全频道直播代理（ysp-live {__version__}）')
    ap .add_argument ('port',nargs ='?',type =int ,default =8767 ,help ='监听端口 (默认 8767)')
    ap .add_argument ('--bind',default ='0.0.0.0',help ='监听地址 (默认 0.0.0.0)')
    ap .add_argument ('--data-dir',default =os .environ .get ('YSP_DATA_DIR',''),help ='数据持久化目录 (默认由 YSP_DATA_DIR 环境变量或脚本所在目录决定)')
    ap .add_argument ('--cache-mb',type =int ,default =200 ,help ='TS 分片内存缓存大小 (MB, 默认 200)')
    ap .add_argument ('--no-4k',action ='store_true',help ='不启动设备协议 (仅走 1080p bkliveinfo)')
    ap .add_argument ('--only-4k',action ='store_true',help ='仅 4K/8K 频道走设备协议 (默认全部 26 个高码率频道走设备协议)')
    ap .add_argument ('--links-per-device',type =int ,default =int (os .environ .get ('YSP_LINKS_PER_DEVICE','6')),help ='单设备高码率链接配额上限 (默认 6, 设为 0 关闭主动轮换)')
    ap .add_argument ('--zap-debounce',type =float ,default =float (os .environ .get ('YSP_ZAP_DEBOUNCE','10.0')),help ='换台防抖秒数: 切台后先出 1080p, 停留超过该秒数才后台请求高码率 (默认 10.0, 设为 0 关闭)')
    ap .add_argument ('--engine-port',type =int ,default =8787 ,help ='Web WASM 引擎端口 (默认 8787)')
    ap .add_argument ('--timeout',type =float ,default =10.0 ,help ='设备协议 HTTP 超时秒数 (默认 10, 注册失败时更快回退 1080p)')
    ap .add_argument ('--no-engine',action ='store_true',help ='不启动 Web WASM 伴生引擎')
    args =ap .parse_args ()
    server_port =args .port 
    engine_port =args .engine_port 
    _engine_disabled =bool (args .no_engine )
    if args .cache_mb >0 :
        global_ts_cache =TsSegmentCache (max_mb =args .cache_mb )
    here =os .path .dirname (os .path .abspath (__file__ ))
    if not _engine_disabled :
        start_companion_engine (here ,engine_port )
    data_dir =args .data_dir or os .environ .get ('YSP_DATA_DIR',here )
    if data_dir and not os .path .exists (data_dir ):
        try :
            os .makedirs (data_dir ,exist_ok =True )
        except OSError :
            data_dir =here 
    test_file =os .path .join (data_dir ,f'.perm_test_{os .getpid ()}')
    try :
        with open (test_file ,'w')as f :
            f .write ('ok')
        os .remove (test_file )
        log (f'[系统] 持久化存储目录: {data_dir } (读写权限正常)')
    except OSError as e :
        log (f'[系统] 警告: 持久化目录 {data_dir } 写入受限 ({e })，状态将保持内存模式')
    global active_backend_channels 
    only_4k_mode =args .only_4k or (os .environ .get ('YSP_ONLY_4K_DEVICE','').lower ()in ('1','true','yes'))
    links_limit =max (0 ,int (args .links_per_device ))
    if args .no_4k :
        active_backend_channels =set ()
        log ('[系统] 高码率模式: 已禁用 (--no-4k)，全频道走 1080p bkliveinfo')
    elif only_4k_mode :
        active_backend_channels =set (TRUE_4K_CHANNELS )
        log ('[系统] 高码率模式: 仅 4K/8K 频道走设备协议 (其余走 1080p bkliveinfo)')
    else :
        active_backend_channels =set (BACKEND_CHANNELS )
        log (f'[系统] 高码率模式: 全部 26 个高码率频道走单设备并发池 (1 台设备, 高码率并发上限: {links_limit } 路, 空闲超 {LINK_IDLE_TIMEOUT }s 释放配额, 换台防抖: {float (args .zap_debounce )}s)')
    engine_args =argparse .Namespace (
    host =args .bind ,port =args .port ,timeout =float (args .timeout ),insecure_tls =False ,cache_ttl =60.0 ,
    stale_while_refresh_ttl =0.0 ,refresh_error_cooldown =5.0 ,playlist_cache_ttl =2.0 ,
    background_refresh_queue_limit =4 ,http_workers =16 ,http_queue_limit =1000 ,
    identity_reset_error_threshold =0 ,identity_reset_cooldown =300.0 ,refresh_interval =1.0 ,
    control_step_jitter_min_ms =0 ,control_step_jitter_max_ms =0 ,heartbeat_interval =30.0 ,
    heartbeat_ttl_guard =60.0 ,session_ttl =7200.0 ,
    meta_json =os .path .join (data_dir ,'proxy-cache-state-rs.json'),
    device_json =os .path .join (data_dir ,'device-state-rs.json'),
    links_per_device =links_limit ,
    zap_debounce =float (args .zap_debounce )
    )
    resolve_paths (engine_args )
    resolver =Resolver (engine_args )
    if not args .no_4k :
        resolver .start_heartbeat ()
        resolver .start_refresh_worker ()
        threading .Thread (target =init_resolver ,daemon =True ,name ='engine-init').start ()
    class _GatewayHTTPServer (ThreadingHTTPServer ):
        daemon_threads =True 
        request_queue_size =128 
    srv =_GatewayHTTPServer ((args .bind ,args .port ),Handler )
    channels_count =len (global_channel_dir .unique_channels ())
    c_yangshi =len ([c for c in global_channel_dir .unique_channels ()if c ['group']=='央视'])
    c_weishi =len ([c for c in global_channel_dir .unique_channels ()if c ['group']=='卫视'])
    RED_BOLD = '\033[1;31m'
    RESET = '\033[0m'

    log ('====================================================================')
    log (f'ysp-live {__version__} 启动成功: {channels_count } 个独立频道 (央视 {c_yangshi } 路, 卫视 {c_weishi } 路)')
    log (f'全频道订阅:   http://localhost:{args .port }/all.m3u')
    log (f'系统健康度:   http://localhost:{args .port }/health')
    log (f'实时诊断日志: http://localhost:{args .port }/diag')
    log (f'{RED_BOLD}--------------------------------------------------------------------{RESET}')
    log (f'{RED_BOLD}📢 首发地址{RESET}')
    log (f'{RED_BOLD}社区：Gary\'s Club ({AUTHOR_COMMUNITY}){RESET}')
    log (f'{RED_BOLD}频道：Gary\'s Club Channel ({AUTHOR_CHANNEL}){RESET}')
    log (f'{RED_BOLD}⚠️ 其他任何分发渠道均非作者本人！{RESET}')
    log (f'{RED_BOLD}===================================================================={RESET}')
    try :
        srv .serve_forever ()
    except KeyboardInterrupt :
        log ('[系统] 服务已停止')
    finally :
        stop_companion_engine ()
if __name__ =='__main__':
    main ()
