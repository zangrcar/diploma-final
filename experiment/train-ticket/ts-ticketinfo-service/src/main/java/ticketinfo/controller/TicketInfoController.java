package ticketinfo.controller;

/**
 * Created by Chenjie Xu on 2017/6/6.
 */

import com.netflix.hystrix.contrib.javanica.annotation.DefaultProperties;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import ticketinfo.entity.Travel;
import ticketinfo.entity.TravelResult;
import ticketinfo.service.TicketInfoService;

import static org.springframework.http.ResponseEntity.ok;

@RestController
@RequestMapping("/api/v1/ticketinfoservice")
@DefaultProperties(defaultFallback = "fallback", commandProperties = {
        @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
})
public class TicketInfoController {

    @Autowired
    TicketInfoService service;

    @GetMapping(path = "/welcome")
    public String home() {
        return "Welcome to [ TicketInfo Service ] !";
    }

    @PostMapping(value = "/ticketinfo")
    @HystrixCommand(fallbackMethod = "queryForTravelFallback")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<TravelResult>> queryForTravel(@javax.validation.Valid @RequestBody Travel info, @RequestHeader HttpHeaders headers) {
        // TravelResult
        return ok(service.queryForTravel(info, headers));
    }

    @GetMapping(value = "/ticketinfo/{name}")
    @HystrixCommand(fallbackMethod = "queryForStationIdFallback")
    public ResponseEntity<Response<String>> queryForStationId(@PathVariable String name, @RequestHeader HttpHeaders headers) {
        // String id
        return ok(service.queryForStationId(name, headers));
    }

    private ResponseEntity<Response<TravelResult>> queryForTravelFallback(@RequestBody Travel info, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<TravelResult>());
    }

    private ResponseEntity<Response<String>> queryForStationIdFallback(@PathVariable String name, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<String>());
    }
}
