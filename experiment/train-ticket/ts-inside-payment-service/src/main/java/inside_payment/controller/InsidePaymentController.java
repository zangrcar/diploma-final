package inside_payment.controller;

import com.netflix.hystrix.contrib.javanica.annotation.DefaultProperties;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import inside_payment.entity.*;
import inside_payment.service.InsidePaymentService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/inside_pay_service")
@DefaultProperties(defaultFallback = "fallback", commandProperties = {
        @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
})
public class InsidePaymentController {

    @Autowired
    public InsidePaymentService service;

    private static final Logger LOGGER = LoggerFactory.getLogger(InsidePaymentController.class);

    @GetMapping(path = "/welcome")
    public String home() {
        return "Welcome to [ InsidePayment Service ] !";
    }

    @PostMapping(value = "/inside_payment")
    @HystrixCommand(fallbackMethod = "payFallback")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Void>> pay(@javax.validation.Valid @RequestBody PaymentInfo info, @RequestHeader HttpHeaders headers) {
        InsidePaymentController.LOGGER.info("[Inside Payment Service][Pay] Pay for: {}", info.getOrderId());
        return ok(service.pay(info, headers));
    }

    @PostMapping(value = "/inside_payment/account")
    public ResponseEntity<Response<Void>> createAccount(@RequestBody AccountInfo info, @RequestHeader HttpHeaders headers) {
        return ok(service.createAccount(info, headers));
    }

    @GetMapping(value = "/inside_payment/{userId}/{money}")
    public ResponseEntity<Response<Void>> addMoney(@PathVariable String userId, @PathVariable
            String money, @RequestHeader HttpHeaders headers) {
        return ok(service.addMoney(userId, money, headers));
    }

    @GetMapping(value = "/inside_payment/payment")
    public ResponseEntity<Response<List<Payment>>> queryPayment(@RequestHeader HttpHeaders headers) {
        return ok(service.queryPayment(headers));
    }

    @GetMapping(value = "/inside_payment/account")
    public ResponseEntity<Response<List<Balance>>> queryAccount(@RequestHeader HttpHeaders headers) {
        return ok(service.queryAccount(headers));
    }

    @GetMapping(value = "/inside_payment/drawback/{userId}/{money}")
    public ResponseEntity<Response<Void>> drawBack(@PathVariable String userId, @PathVariable String money, @RequestHeader HttpHeaders headers) {
        return ok(service.drawBack(userId, money, headers));
    }

    @PostMapping(value = "/inside_payment/difference")
    @HystrixCommand(fallbackMethod = "payDifferenceFallback")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Void>> payDifference(@javax.validation.Valid @RequestBody PaymentDifferenceInfo info, @RequestHeader HttpHeaders headers) {
        return ok(service.payDifference(info.toPaymentInfo(), headers));
    }

    @GetMapping(value = "/inside_payment/money")
    public ResponseEntity<Response<Void>> queryAddMoney(@RequestHeader HttpHeaders headers) {
        return ok(service.queryAddMoney(headers));
    }

    private ResponseEntity<Response<Void>> payFallback(@RequestBody PaymentInfo info, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<Void>());
    }

    private ResponseEntity<Response<Void>> payDifferenceFallback(@RequestBody PaymentDifferenceInfo info, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<Void>());
    }
}
