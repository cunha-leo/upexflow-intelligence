"""Immutable portfolio/product/campaign scope registry (Issue #12)."""
from dataclasses import dataclass
from types import MappingProxyType

@dataclass(frozen=True)
class CampaignScope:
    portfolio_id: str
    account_id: str
    product_key: str
    hotmart_product_id: int
    campaign_key: str
    campaign_id: str
    ad_ids: tuple[str, ...]
    xcod_prefix: str

    @property
    def xcodes(self):
        return tuple(self.xcod_prefix + ad for ad in self.ad_ids)

UPEXFLOW = "1626300369207995"
LEONARDO = "350666871461151"
SCOPES = MappingProxyType({
    "mapa_criterio_v2_202612": CampaignScope(UPEXFLOW, "1778865116534003", "mapa", 9097865, "mapa_criterio_v2_202612", "120252956562240503", ("120252960922250503", "120252961125870503", "120252961225530503", "120252961190100503"), "ma"),
    "mapa_criterio_t03_202612": CampaignScope(UPEXFLOW, "1778865116534003", "mapa", 9097865, "mapa_criterio_t03_202612", "120252999997100503", ("120252999997120503", "120253000388110503"), "ma"),
    "mapa_criterio_t04_202612": CampaignScope(UPEXFLOW, "1778865116534003", "mapa", 9097865, "mapa_criterio_t04_202612", "120253025750210503", ("120253025799700503", "120253025774020503"), "ma"),
    "mapa_criterio_t05_br_202612": CampaignScope(UPEXFLOW, "1778865116534003", "mapa", 9097865, "mapa_criterio_t05_br_202612", "120253102636340503", ("120253103353010503", "120253103343250503"), "ma"),
    "mapa_criterio_t05_latam_202612": CampaignScope(UPEXFLOW, "1778865116534003", "mapa", 9205660, "mapa_criterio_t05_latam_202612", "120253102958080503", ("120253103368230503", "120253103375560503"), "ml"),
    # PressOpen is an advertising identity/pixel shared within Leonardo's portfolio,
    # not a product. Campaigns remain owned by their respective Hotmart product.
    "pressopen_travessas_t01": CampaignScope(LEONARDO, "1664444068796205", "travessas-que-encantam", 9229361, "pressopen_travessas_t01", "120252955674340548", ("120252955737470548", "120252955737530548"), "pt"),
    "pressopen_travessas_t03": CampaignScope(LEONARDO, "1664444068796205", "travessas-que-encantam", 9229361, "pressopen_travessas_t03", "120252974321800548", ("120252974380270548", "120252974380260548"), "pt"),
    "ads202": CampaignScope(LEONARDO, "1664444068796205", "trade-em-numeros", 4083679, "ads202", "120252891242400548", ("120252891242410548",), "tn"),
})

def resolve(portfolio_id, account_id, product_key, campaign_key):
    scope = SCOPES.get(campaign_key)
    if not scope or (portfolio_id, account_id, product_key) != (scope.portfolio_id, scope.account_id, scope.product_key):
        raise ValueError("invalid_or_cross_portfolio_scope")
    return scope

def cache_scope(scope):
    return (scope.portfolio_id, scope.account_id, scope.product_key, scope.campaign_id)
