package user.controller;

import com.netflix.hystrix.contrib.javanica.annotation.DefaultProperties;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import org.springframework.web.bind.annotation.*;
import user.dto.UserDto;
import user.dto.UserRegistrationResponse;
import user.entity.User;
import user.service.UserService;

import java.util.List;
import java.util.UUID;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/userservice/users")
@DefaultProperties(defaultFallback = "fallback", commandProperties = {
        @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
})
public class UserController {

    @Autowired
    private UserService userService;

    @GetMapping("/hello")
    public String testHello() {
        return "Hello";
    }

    @GetMapping
    public ResponseEntity<Response<List<User>>> getAllUser(@RequestHeader HttpHeaders headers) {
        return ok(userService.getAllUsers(headers));
    }

    @GetMapping("/{userName}")
    public ResponseEntity<Response<User>> getUserByUserName(@PathVariable String userName, @RequestHeader HttpHeaders headers) {
        return ok(userService.findByUserName(userName, headers));
    }
    @GetMapping("/id/{userId}")
    public ResponseEntity<Response<User>> getUserByUserId(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String userId, @RequestHeader HttpHeaders headers) {
        return ok(userService.findByUserId(userId, headers));
    }

    @PostMapping("/register")
    @HystrixCommand(fallbackMethod = "registerUserFallback")
    @ResponseStatus(HttpStatus.CREATED)
    @ApiResponses({@ApiResponse(responseCode = "201", description = "Registration envelope", content = @Content(schema = @Schema(implementation = UserRegistrationResponse.class))), @ApiResponse(responseCode = "200", description = "Hystrix fallback with empty envelope", content = @Content(schema = @Schema(implementation = UserRegistrationResponse.class)))})
    public ResponseEntity<Response<User>> registerUser(@RequestBody UserDto userDto, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.status(HttpStatus.CREATED).body(userService.saveUser(userDto, headers));
    }


    @DeleteMapping("/{userId}")
    @HystrixCommand(fallbackMethod = "deleteUserByIdFallback")
    public ResponseEntity<Response<Void>> deleteUserById(@PathVariable String userId,
                                                   @RequestHeader HttpHeaders headers) {
        // only admin token can delete
        return ok(userService.deleteUser(UUID.fromString(userId), headers));
    }

    @PutMapping
    public ResponseEntity<Response<User>> updateUser(@RequestBody UserDto user,
                                               @RequestHeader HttpHeaders headers) {
        return ok(userService.updateUser(user, headers));
    }

    private ResponseEntity<Response<User>> registerUserFallback(@RequestBody UserDto userDto, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<User>());
    }

    private ResponseEntity<Response<Void>> deleteUserByIdFallback(@PathVariable String userId,
                                                   @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<Void>());
    }
}
