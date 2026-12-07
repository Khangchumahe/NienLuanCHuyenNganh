"""Count provider attempts at SDK transport boundaries for one evaluation run."""
from collections import Counter
from contextlib import ExitStack, contextmanager
from functools import wraps
import hashlib
import json
import threading
import time
from unittest.mock import patch


class CallBudgetExceeded(RuntimeError):
    pass


STOP_REASON = 'dừng vì hạn mức lượt gọi'


class ProviderBudget:
    def __init__(self, limit, rpm=None):
        self.limit = limit
        self.interval = 60 / rpm if rpm else 0
        self.next_call = 0.0
        self.lock = threading.Lock()
        self.by_surface = Counter()
        self.failed_requests = set()
        self.calls = self.retries = 0
        self.tokens = Counter()
        self.usage_counts = Counter()
        self.denied = False
        self.started = time.monotonic()

    def start_step(self):
        with self.lock:
            self.failed_requests.clear()

    def check(self):
        if self.denied:
            raise CallBudgetExceeded(STOP_REASON)

    def begin(self, surface, signature):
        key = (surface, hashlib.sha256(repr(signature).encode('utf-8')).digest())
        with self.lock:
            if self.limit is not None and self.calls >= self.limit:
                self.denied = True
                raise CallBudgetExceeded(STOP_REASON)
            now = time.monotonic()
            delay = max(0, self.next_call - now)
            self.next_call = max(now, self.next_call) + self.interval
            self.calls += 1
            self.by_surface[surface] += 1
            if key in self.failed_requests:
                self.retries += 1
        if delay:
            time.sleep(delay)
        return key

    def finish(self, key, *, failed=False, response=None):
        with self.lock:
            if failed:
                self.failed_requests.add(key)
            else:
                self.failed_requests.discard(key)
        if response is not None:
            self.observe_usage(response)

    def observe_usage(self, response):
        def field(mapping, *keys):
            for key in keys:
                value = mapping.get(key) if isinstance(mapping,dict) else getattr(mapping,key,None)
                if value is not None:
                    return value
            return None

        usage = field(response,'usage_metadata','usageMetadata')
        if usage is None:
            usage=response
        inputs=field(usage,'prompt_token_count','promptTokenCount','prompt_eval_count')
        outputs=field(usage,'candidates_token_count','candidatesTokenCount','eval_count')
        with self.lock:
            for name,value in (('input',inputs),('output',outputs)):
                if type(value) is int and value>=0:
                    self.tokens[name]+=value
                    self.usage_counts[name]+=1

    def snapshot(self):
        with self.lock:
            return {'actual_provider_calls':self.calls,'retry_count':self.retries,
                    'calls_by_surface':dict(self.by_surface),
                    'actual_tokens':{name:self.tokens[name] if self.usage_counts[name] else None for name in ('input','output')},
                    'responses_with_token_usage':{name:self.usage_counts[name] for name in ('input','output')},
                    'elapsed_seconds':round(time.monotonic()-self.started,3)}


def counted(original, budget, surface, signature, *, async_call=False, adapt=None, complete=None):
    """Count attempts, including failures, before invoking the original SDK method."""
    def prepare(owner,args,kwargs):
        identity=signature(*args,**kwargs)
        if identity is None:
            return None,kwargs
        return budget.begin(surface,identity),adapt(kwargs) if adapt else kwargs

    def finish(key,result):
        if key is not None:
            if complete:
                complete(budget,key,result)
            else:
                budget.finish(key,response=result)
        return result

    @wraps(original)
    def sync(owner,*args,**kwargs):
        key,kwargs=prepare(owner,args,kwargs)
        try:
            result=original(owner,*args,**kwargs)
        except BaseException:
            if key is not None:
                budget.finish(key,failed=True)
            raise
        return finish(key,result)

    @wraps(original)
    async def async_(owner,*args,**kwargs):
        key,kwargs=prepare(owner,args,kwargs)
        try:
            result=await original(owner,*args,**kwargs)
        except BaseException:
            if key is not None:
                budget.finish(key,failed=True)
            raise
        return finish(key,result)

    return async_ if async_call else sync


def _genai_done(budget,key,response):
    try:
        payload=response.json
    except (ValueError,AttributeError):
        payload=None
    budget.finish(key,response=payload)


def _ollama_done(budget,key,response):
    budget.finish(key,failed=response.status_code>=400)
    observed=False

    def observe(payload):
        nonlocal observed
        if not observed and isinstance(payload,dict) and any(k in payload for k in ('prompt_eval_count','eval_count')):
            observed=True
            budget.observe_usage(payload)

    original_json=response.json
    original_lines=response.iter_lines
    original_async=response.aiter_lines

    def record_json(*args,**kwargs):
        payload=original_json(*args,**kwargs)
        observe(payload)
        return payload

    def observe_line(line):
        if not observed:
            try:
                observe(json.loads(line))
            except ValueError:
                pass

    def lines():
        for line in original_lines():
            observe_line(line)
            yield line

    async def async_lines():
        async for line in original_async():
            observe_line(line)
            yield line

    response.json=record_json
    response.iter_lines=lines
    response.aiter_lines=async_lines


def _no_grpc_retry(original):
    @wraps(original)
    def create_channel(*args,**kwargs):
        options=dict(kwargs.get('options') or ())
        options['grpc.enable_retries']=0
        return original(*args,**{**kwargs,'options':tuple(options.items())})
    return create_channel


@contextmanager
def provider_limits(budget, *, native_gemini=False, judge='off'):
    """Patch only the SDKs exercised by this standalone evaluation process."""
    with ExitStack() as stack:
        def wrap(cls,name,surface,signature,**options):
            original=getattr(cls,name)
            stack.enter_context(patch.object(cls,name,counted(original,budget,surface,signature,**options)))

        if native_gemini or judge=='gemini':
            from google.genai._api_client import BaseApiClient

            def sdk_signature(http_request,*args,**kwargs):
                return (http_request.method,http_request.url,http_request.data)

            for name,async_call in (('_request_once',False),('_async_request_once',True)):
                wrap(BaseApiClient,name,'gemini_sdk',sdk_signature,async_call=async_call,complete=_genai_done)
        if judge=='gemini':
            from google.ai.generativelanguage_v1beta.services.generative_service import (
                GenerativeServiceAsyncClient, GenerativeServiceClient,
            )
            from google.api_core import grpc_helpers, grpc_helpers_async
            for module in (grpc_helpers,grpc_helpers_async):
                stack.enter_context(patch.object(module,'create_channel',_no_grpc_retry(module.create_channel)))

            for cls,async_call in ((GenerativeServiceClient,False),(GenerativeServiceAsyncClient,True)):
                for rpc in ('generate_content','embed_content','batch_embed_contents'):
                    def signature(*args,_rpc=rpc,**kwargs):
                        return (_rpc,args,kwargs.get('request'),kwargs.get('model'),kwargs.get('contents'))
                    wrap(cls,rpc,'gemini_gapic',signature,async_call=async_call,
                         adapt=lambda args:{**args,'retry':None})
        if judge=='ollama':
            import httpx
            from ollama._client import BaseClient
            original_init=BaseClient.__init__

            def ollama_init(owner,*args,**kwargs):
                return original_init(owner,*args,**{**kwargs,'follow_redirects':False})

            def ollama_request(request):
                if request.method=='POST' and request.url.path.endswith(('/api/chat','/api/generate','/api/embed','/api/embeddings')):
                    return (request.url.path,request.content)
                return None

            stack.enter_context(patch.object(BaseClient,'__init__',ollama_init))
            for cls,async_call in ((httpx.Client,False),(httpx.AsyncClient,True)):
                wrap(cls,'_send_single_request','ollama_http',ollama_request,async_call=async_call,complete=_ollama_done)
        yield
