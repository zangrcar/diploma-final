package price.controller;

import edu.fudan.common.util.Response;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import price.entity.PriceConfig;
import price.service.PriceService;
import java.util.List;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/priceservice")
public class PriceController {

    @Autowired
    PriceService service;

    @GetMapping(path = "/prices/welcome")
    public String home() {
        return "Welcome to [ Price Service ] !";
    }

    @GetMapping(value = "/prices/{routeId}/{trainType}")
    public ResponseEntity<Response<PriceConfig>> query(@PathVariable String routeId, @PathVariable String trainType,
                            @RequestHeader HttpHeaders headers) {
        return ok(service.findByRouteIdAndTrainType(routeId, trainType, headers));
    }

    @GetMapping(value = "/prices")
    public ResponseEntity<Response<List<PriceConfig>>> queryAll(@RequestHeader HttpHeaders headers) {
        return ok(service.findAllPriceConfig(headers));
    }

    @PostMapping(value = "/prices")
    @ResponseStatus(HttpStatus.CREATED)
    public ResponseEntity<Response<PriceConfig>> create(@RequestBody PriceConfig info,
                                @RequestHeader HttpHeaders headers) {
        return new ResponseEntity<>(service.createNewPriceConfig(info, headers), HttpStatus.CREATED);
    }

    @DeleteMapping(value = "/prices")
    public ResponseEntity<Response<PriceConfig>> delete(@RequestBody PriceConfig info, @RequestHeader HttpHeaders headers) {
        return ok(service.deletePriceConfig(info, headers));
    }

    @PutMapping(value = "/prices")
    public ResponseEntity<Response<PriceConfig>> update(@RequestBody PriceConfig info, @RequestHeader HttpHeaders headers) {
        return ok(service.updatePriceConfig(info, headers));
    }
}
