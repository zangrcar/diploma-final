package travel.controller;

import com.netflix.hystrix.contrib.javanica.annotation.DefaultProperties;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import org.springframework.web.bind.annotation.*;
import travel.entity.*;
import travel.service.TravelService;

import java.util.ArrayList;
import java.util.List;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/travelservice")
@DefaultProperties(defaultFallback = "fallback", commandProperties = {
        @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
})
public class TravelController {

    @Autowired
    private TravelService travelService;

    private static final Logger LOGGER = LoggerFactory.getLogger(TravelController.class);

    @GetMapping(path = "/welcome")
    public String home(@RequestHeader HttpHeaders headers) {
        return "Welcome to [ Travel Service ] !";
    }

    @GetMapping(value = "/train_types/{tripId}")
    @HystrixCommand(fallbackMethod = "getTrainTypeByTripIdFallback")
    public ResponseEntity<Response<TrainType>> getTrainTypeByTripId(@PathVariable String tripId,
                                           @RequestHeader HttpHeaders headers) {
        // TrainType
        return ok(travelService.getTrainTypeByTripId(tripId, headers));
    }

    @GetMapping(value = "/routes/{tripId}")
    @HystrixCommand(fallbackMethod = "getRouteByTripIdFallback")
    public ResponseEntity<Response<Route>> getRouteByTripId(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Trip id; ids shorter than 2 characters get a controlled failure response", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", minLength = 2)) String tripId,
                                       @RequestHeader HttpHeaders headers) {
        TravelController.LOGGER.info("[Get Route By Trip ID] TripId: {}", tripId);
        //Route
        return ok(travelService.getRouteByTripId(tripId, headers));
    }

    @PostMapping(value = "/trips/routes")
    public ResponseEntity<Response<ArrayList<ArrayList<Trip>>>> getTripsByRouteId(@io.swagger.v3.oas.annotations.parameters.RequestBody(description = "Route ids; an empty list gets a controlled failure response") @RequestBody ArrayList<String> routeIds,
                                        @RequestHeader HttpHeaders headers) {
        // ArrayList<ArrayList<Trip>>
        return ok(travelService.getTripByRoute(routeIds, headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(value = "/trips")
    @ResponseStatus(HttpStatus.CREATED)
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Void>> createTrip(@javax.validation.Valid @RequestBody TravelInfo routeIds, @RequestHeader HttpHeaders headers) {
        // null
        return new ResponseEntity<>(travelService.create(routeIds, headers), HttpStatus.CREATED);
    }

    /**
     * Return Trip only, no left ticket information
     *
     * @param tripId trip id
     * @param headers headers
     * @return HttpEntity
     */
    @CrossOrigin(origins = "*")
    @GetMapping(value = "/trips/{tripId}")
    public ResponseEntity<Response<Trip>> retrieve(@PathVariable String tripId, @RequestHeader HttpHeaders headers) {
        // Trip
        return ok(travelService.retrieve(tripId, headers));
    }

    @CrossOrigin(origins = "*")
    @PutMapping(value = "/trips")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Trip>> updateTrip(@javax.validation.Valid @RequestBody TravelInfo info, @RequestHeader HttpHeaders headers) {
        // Trip
        return ok(travelService.update(info, headers));
    }

    @CrossOrigin(origins = "*")
    @DeleteMapping(value = "/trips/{tripId}")
    public ResponseEntity<Response<String>> deleteTrip(@PathVariable String tripId, @RequestHeader HttpHeaders headers) {
        // string
        return ok(travelService.delete(tripId, headers));
    }

    /**
     * Return Trips and the remaining tickets
     *
     * @param info trip info
     * @param headers headers
     * @return HttpEntity
     */
    @CrossOrigin(origins = "*")
    @PostMapping(value = "/trips/left")
    @HystrixCommand(fallbackMethod = "queryInfoFallback")
    @ApiResponse(responseCode = "200", description = "Normal search envelope, or a bare empty list for missing search input", content = @Content(mediaType = "application/json", schema = @Schema(oneOf = {TripSearchResponse.class, TripResponseList.class})))
    public ResponseEntity<Object> queryInfo(@RequestBody TripInfo info, @RequestHeader HttpHeaders headers) {
        if (info.getStartingPlace() == null || info.getStartingPlace().length() == 0 ||
                info.getEndPlace() == null || info.getEndPlace().length() == 0 ||
                info.getDepartureTime() == null) {
            TravelController.LOGGER.info("[Travel Service][Travel Query] Fail.Something null.");
            ArrayList<TripResponse> errorList = new ArrayList<>();
            return ok(errorList);
        }
        TravelController.LOGGER.info("[Travel Service] Query TripResponse");
        return ok(travelService.query(info, headers));
    }

    /**
     * Return a Trip and the remaining
     *
     * @param gtdi trip all detail info
     * @param headers headers
     * @return HttpEntity
     */
    @CrossOrigin(origins = "*")
    @PostMapping(value = "/trip_detail")
    @HystrixCommand(fallbackMethod = "getTripAllDetailInfoFallback")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<TripAllDetail>> getTripAllDetailInfo(@javax.validation.Valid @RequestBody TripAllDetailInfo gtdi, @RequestHeader HttpHeaders headers) {
        // TripAllDetailInfo
        // TripAllDetail tripAllDetail
        return ok(travelService.getTripAllDetailInfo(gtdi, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(value = "/trips")
    public ResponseEntity<Response<List<Trip>>> queryAll(@RequestHeader HttpHeaders headers) {
        // List<Trip>
        return ok(travelService.queryAll(headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(value = "/admin_trip")
    @HystrixCommand(fallbackMethod = "adminQueryAllFallback")
    public ResponseEntity<Response<List<AdminTrip>>> adminQueryAll(@RequestHeader HttpHeaders headers) {
        // ArrayList<AdminTrip>
        return ok(travelService.adminQueryAll(headers));
    }

    private ResponseEntity<Response<TrainType>> getTrainTypeByTripIdFallback(@PathVariable String tripId,
                                           @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<TrainType>());
    }

    private ResponseEntity<Response<Route>> getRouteByTripIdFallback(@PathVariable String tripId,
                                       @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<Route>());
    }

    private ResponseEntity<Response<TripAllDetail>> getTripAllDetailInfoFallback(@RequestBody TripAllDetailInfo gtdi, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<TripAllDetail>());
    }

    private ResponseEntity<Response<List<AdminTrip>>> adminQueryAllFallback(@RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<List<AdminTrip>>());
    }

    private ResponseEntity<Object> queryInfoFallback(@RequestBody TripInfo info, @RequestHeader HttpHeaders headers) {
        return ok(new Response<>());
    }
}
