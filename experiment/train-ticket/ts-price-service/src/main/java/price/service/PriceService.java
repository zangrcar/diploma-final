package price.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;

import price.entity.PriceConfig;

import java.util.List;


/**
 * @author fdse
 */
public interface PriceService {

    Response<PriceConfig> createNewPriceConfig(PriceConfig priceConfig, HttpHeaders headers);

    PriceConfig findById(String id, HttpHeaders headers);

    Response<PriceConfig> findByRouteIdAndTrainType(String routeId, String trainType, HttpHeaders headers);

    Response<List<PriceConfig>> findAllPriceConfig(HttpHeaders headers);

    Response<PriceConfig> deletePriceConfig(PriceConfig c, HttpHeaders headers);

    Response<PriceConfig> updatePriceConfig(PriceConfig c, HttpHeaders headers);

}
