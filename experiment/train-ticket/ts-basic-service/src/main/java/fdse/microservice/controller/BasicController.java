package fdse.microservice.controller;

import com.netflix.hystrix.contrib.javanica.annotation.DefaultProperties;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import fdse.microservice.entity.Travel;
import fdse.microservice.entity.TravelResult;
import fdse.microservice.service.BasicService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author Chenjie
 * @date 2017/6/6.
 */
@RestController
@RequestMapping("/api/v1/basicservice")
@DefaultProperties(defaultFallback = "fallback", commandProperties = {
        @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
})
public class BasicController {

    @Autowired
    BasicService service;

    @GetMapping(path = "/welcome")
    public String home(@RequestHeader HttpHeaders headers) {
        return "Welcome to [ Basic Service ] !";
    }

    @PostMapping(value = "/basic/travel")
    @HystrixCommand(fallbackMethod = "queryForTravelFallback")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<TravelResult>> queryForTravel(@javax.validation.Valid @RequestBody Travel info, @RequestHeader HttpHeaders headers) {
        // TravelResult
        return ok(service.queryForTravel(info, headers));
    }

    @GetMapping(value = "/basic/{stationName}")
    @HystrixCommand(fallbackMethod = "queryForStationIdFallback")
    public ResponseEntity<Response<String>> queryForStationId(@PathVariable String stationName, @RequestHeader HttpHeaders headers) {
        // String id
        return ok(service.queryForStationId(stationName, headers));
    }

    private ResponseEntity<Response<TravelResult>> queryForTravelFallback(@RequestBody Travel info, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<TravelResult>());
    }

    private ResponseEntity<Response<String>> queryForStationIdFallback(@PathVariable String stationName, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<String>());
    }
}
