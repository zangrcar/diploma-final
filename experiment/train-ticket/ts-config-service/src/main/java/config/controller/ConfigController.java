package config.controller;

import config.entity.Config;
import config.entity.ConfigRequest;
import config.service.ConfigService;
import edu.fudan.common.util.Response;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;


import java.util.List;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author  Chenjie Xu
 * @date 2017/5/11.
 */
@RestController
@RequestMapping("api/v1/configservice")
public class ConfigController {

    @Autowired
    private ConfigService configService;

    @GetMapping(path = "/welcome")
    public String home(@RequestHeader HttpHeaders headers) {
        return "Welcome to [ Config Service ] !";
    }

    @CrossOrigin(origins = "*")
    @GetMapping(value = "/configs")
    public ResponseEntity<Response<List<Config>>> queryAll(@RequestHeader HttpHeaders headers) {
        return ok(configService.queryAll(headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(value = "/configs")
    @ResponseStatus(HttpStatus.CREATED)
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Config>> createConfig(@javax.validation.Valid @RequestBody ConfigRequest request, @RequestHeader HttpHeaders headers) {
        return new ResponseEntity<>(configService.create(request.toConfig(), headers), HttpStatus.CREATED);
    }

    @CrossOrigin(origins = "*")
    @PutMapping(value = "/configs")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Config>> updateConfig(@javax.validation.Valid @RequestBody ConfigRequest request, @RequestHeader HttpHeaders headers) {
        return ok(configService.update(request.toConfig(), headers));
    }


    @CrossOrigin(origins = "*")
    @DeleteMapping(value = "/configs/{configName}")
    public ResponseEntity<Response<Config>> deleteConfig(@PathVariable String configName, @RequestHeader HttpHeaders headers) {
        return ok(configService.delete(configName, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(value = "/configs/{configName}")
    public ResponseEntity<Response<Config>> retrieve(@PathVariable String configName, @RequestHeader HttpHeaders headers) {
        return ok(configService.query(configName, headers));
    }



}
