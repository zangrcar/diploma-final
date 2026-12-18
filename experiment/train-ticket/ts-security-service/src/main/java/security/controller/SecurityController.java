package security.controller;

import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import security.entity.*;
import security.service.SecurityService;

import java.util.List;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/securityservice")
public class SecurityController {

    @Autowired
    private SecurityService securityService;

    private static final Logger LOGGER = LoggerFactory.getLogger(SecurityController.class);

    @GetMapping(value = "/welcome")
    public String home(@RequestHeader HttpHeaders headers) {
        return "welcome to [Security Service]";
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/securityConfigs")
    public ResponseEntity<Response<List<SecurityConfig>>> findAllSecurityConfig(@RequestHeader HttpHeaders headers) {
        SecurityController.LOGGER.info("[Security Service][Find All]");
        return ok(securityService.findAllSecurityConfig(headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/securityConfigs")
    public ResponseEntity<Response<SecurityConfig>> create(@RequestBody SecurityConfig info, @RequestHeader HttpHeaders headers) {
        SecurityController.LOGGER.info("[Security Service][Create] Name: {}", info.getName());
        return ok(securityService.addNewSecurityConfig(info, headers));
    }

    @CrossOrigin(origins = "*")
    @PutMapping(path = "/securityConfigs")
    public ResponseEntity<Response<SecurityConfig>> update(@RequestBody SecurityConfig info, @RequestHeader HttpHeaders headers) {
        SecurityController.LOGGER.info("[Security Service][Update] Name: {}", info.getName());
        return ok(securityService.modifySecurityConfig(info, headers));
    }

    @CrossOrigin(origins = "*")
    @DeleteMapping(path = "/securityConfigs/{id}")
    public ResponseEntity<Response<String>> delete(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String id, @RequestHeader HttpHeaders headers) {
        SecurityController.LOGGER.info("[Security Service][Delete] Id: {}", id);
        return ok(securityService.deleteSecurityConfig(id, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/securityConfigs/{accountId}")
    @HystrixCommand(fallbackMethod = "checkFallback", commandProperties = {
            @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
    })
    public ResponseEntity<Response<String>> check(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String accountId, @RequestHeader HttpHeaders headers) {
        SecurityController.LOGGER.info("[Security Service][Check Security] Check Account Id: {}", accountId);
        return ok(securityService.check(accountId, headers));
    }


    private ResponseEntity<Response<String>> checkFallback(@PathVariable String accountId, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<String>());
    }
}
