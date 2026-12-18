package com.trainticket;

import io.swagger.v3.oas.models.media.IntegerSchema;
import org.springdoc.core.SpringDocUtils;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.EnableAspectJAutoProxy;
import org.springframework.integration.annotation.IntegrationComponentScan;
import org.springframework.scheduling.annotation.EnableAsync;

/**
 * @author fdse
 */
@SpringBootApplication
@EnableAspectJAutoProxy(proxyTargetClass = true)
@EnableAsync
@IntegrationComponentScan
public class PaymentApplication {
    static {
        SpringDocUtils.getConfig().replaceWithSchema(java.util.Date.class, new IntegerSchema().format("int64"));
    }


	public static void main(String[] args) {
		SpringApplication.run(PaymentApplication.class, args);
	}
}
