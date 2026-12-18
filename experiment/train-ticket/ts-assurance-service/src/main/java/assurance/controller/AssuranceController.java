package assurance.controller;

import assurance.entity.Assurance;
import assurance.entity.AssuranceTypeBean;
import assurance.entity.PlainAssurance;
import assurance.service.AssuranceService;
import edu.fudan.common.util.Response;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/assuranceservice")
public class AssuranceController {

    @Autowired
    private AssuranceService assuranceService;

    private static final Logger LOGGER = LoggerFactory.getLogger(AssuranceController.class);

    @GetMapping(path = "/welcome")
    public String home(@RequestHeader HttpHeaders headers) {
        return "Welcome to [ Assurance Service ] !";
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/assurances")
    public ResponseEntity<Response<List<PlainAssurance>>> getAllAssurances(@RequestHeader HttpHeaders headers) {
        AssuranceController.LOGGER.info("[Assurances Service][Get All Assurances]");
        return ok(assuranceService.getAllAssurances(headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/assurances/types")
    public ResponseEntity<Response<List<AssuranceTypeBean>>> getAllAssuranceType(@RequestHeader HttpHeaders headers) {
        AssuranceController.LOGGER.info("[Assurances Service][Get Assurance Type]");
        return ok(assuranceService.getAllAssuranceTypes(headers));
    }

    @CrossOrigin(origins = "*")
    @DeleteMapping(path = "/assurances/assuranceid/{assuranceId}")
    public ResponseEntity<Response<UUID>> deleteAssurance(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String assuranceId, @RequestHeader HttpHeaders headers) {
        AssuranceController.LOGGER.info("[Assurances Service][Delete Assurance]");
        return ok(assuranceService.deleteById(UUID.fromString(assuranceId), headers));
    }

    @CrossOrigin(origins = "*")
    @DeleteMapping(path = "/assurances/orderid/{orderId}")
    public ResponseEntity<Response<UUID>> deleteAssuranceByOrderId(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        AssuranceController.LOGGER.info("[Assurances Service][Delete Assurance by orderId]");
        return ok(assuranceService.deleteByOrderId(UUID.fromString(orderId), headers));
    }

    @CrossOrigin(origins = "*")
    @PatchMapping(path = "/assurances/{assuranceId}/{orderId}/{typeIndex}")
    public ResponseEntity<Response<Assurance>> modifyAssurance(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String assuranceId,
                                      @PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId,
                                      @PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "AssuranceType index; 1 is the only defined type, other values get a controlled failure response", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "integer", format = "int32", minimum = "1", maximum = "1")) int typeIndex, @RequestHeader HttpHeaders headers) {
        AssuranceController.LOGGER.info("[Assurances Service][Modify Assurance]");
        return ok(assuranceService.modify(assuranceId, orderId, typeIndex, headers));
    }


    @CrossOrigin(origins = "*")
    @GetMapping(path = "/assurances/{typeIndex}/{orderId}")
    public ResponseEntity<Response<Assurance>> createNewAssurance(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "AssuranceType index; 1 is the only defined type, other values get a controlled failure response", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "integer", format = "int32", minimum = "1", maximum = "1")) int typeIndex, @PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        //Assurance
        return ok(assuranceService.create(typeIndex, orderId, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/assurances/assuranceid/{assuranceId}")
    public ResponseEntity<Response<Assurance>> getAssuranceById(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String assuranceId, @RequestHeader HttpHeaders headers) {
        return ok(assuranceService.findAssuranceById(UUID.fromString(assuranceId), headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/assurance/orderid/{orderId}")
    public ResponseEntity<Response<Assurance>> findAssuranceByOrderId(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        return ok(assuranceService.findAssuranceByOrderId(UUID.fromString(orderId), headers));
    }

}
