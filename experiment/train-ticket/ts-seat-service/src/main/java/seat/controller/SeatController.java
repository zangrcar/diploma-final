package seat.controller;

import com.netflix.hystrix.contrib.javanica.annotation.DefaultProperties;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import seat.entity.Seat;
import seat.entity.Ticket;
import seat.service.SeatService;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/seatservice")
@DefaultProperties(defaultFallback = "fallback", commandProperties = {
        @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
})
public class SeatController {

    @Autowired
    private SeatService seatService;

    @GetMapping(path = "/welcome")
    public String home() {
        return "Welcome to [ Seat Service ] !";
    }

    /**
     * Assign seats by seat request
     *
     * @param seatRequest seat request
     * @param headers headers
     * @return HttpEntity
     */
    @CrossOrigin(origins = "*")
    @PostMapping(value = "/seats")
    @HystrixCommand(fallbackMethod = "createFallback")
    public ResponseEntity<Response<Ticket>> create(@RequestBody Seat seatRequest, @RequestHeader HttpHeaders headers) {
        return ok(seatService.distributeSeat(seatRequest, headers));
    }

    /**
     * get left ticket of interval
     * query specific interval residual
     *
     * @param seatRequest seat request
     * @param headers headers
     * @return HttpEntity
     */
    @CrossOrigin(origins = "*")
    @PostMapping(value = "/seats/left_tickets")
    @HystrixCommand(fallbackMethod = "getLeftTicketOfIntervalFallback")
    public ResponseEntity<Response<Integer>> getLeftTicketOfInterval(@RequestBody Seat seatRequest, @RequestHeader HttpHeaders headers) {
        // int
        return ok(seatService.getLeftTicketOfInterval(seatRequest, headers));
    }

    private ResponseEntity<Response<Ticket>> createFallback(@RequestBody Seat seatRequest, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<Ticket>());
    }

    private ResponseEntity<Response<Integer>> getLeftTicketOfIntervalFallback(@RequestBody Seat seatRequest, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<Integer>());
    }
}
